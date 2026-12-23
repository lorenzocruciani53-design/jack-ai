"""Correzioni del 20/12/2026 all'archivio delle chat (app/storage.py), con Supabase imitato: niente servizi veri.
- chi ha piu' di 1000 chat: quelle protette dal PIN oltre la millesima restano protette (Supabase da' 1000 righe per
  richiesta: prima le altre risultavano «normali», visibili nella ricerca e nell'esportazione senza PIN), e la ricerca
  guarda anche le chat oltre la millesima;
- se il database da' un errore passeggero, leggere una chat o un progetto riprova una volta invece di rispondere
  subito «non c'e'»; se non va nemmeno cosi' resta scritto nei log; un identificativo scritto male non arriva
  nemmeno al database."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="")
import contextlib, io, time, uuid
from app import storage

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra), flush=True)
    ok &= bool(c)


RICHIESTE = []        # (tabella, da, a) di ogni richiesta fatta al database finto
GUASTI = {"n": 0, "lento": False}   # le prossime n richieste danno errore
orologio = [0.0]


class _Query:
    def __init__(s, db, tabella):
        s.db, s.tabella, s.filtri, s.n, s.ordini, s.da, s.a = db, tabella, [], None, [], None, None
    def select(s, *_a, **_k): return s
    def eq(s, col, v): s.filtri.append(lambda r: r.get(col) == v); return s
    def in_(s, col, vals): vals = set(vals); s.filtri.append(lambda r: r.get(col) in vals); return s
    def ilike(s, col, modello): t = modello.strip("%").lower(); s.filtri.append(lambda r: t in r[col].lower()); return s
    def order(s, col, desc=False): s.ordini.append((col, desc)); return s
    def limit(s, n): s.n = n; return s
    def range(s, da, a): s.da, s.a = da, a; return s
    def execute(s):
        RICHIESTE.append((s.tabella, s.da, s.a))
        if GUASTI["n"] > 0:
            GUASTI["n"] -= 1
            if GUASTI["lento"]:
                orologio[0] += 10  # la risposta (sbagliata) arriva dopo dieci secondi
            raise ConnectionError("il database non risponde")
        righe = [r for r in s.db[s.tabella] if all(f(r) for f in s.filtri)]
        for col, desc in reversed(s.ordini):
            righe.sort(key=lambda r: r.get(col) if r.get(col) is not None else "", reverse=desc)
        if s.da is not None:
            righe = righe[s.da:s.a + 1]
        righe = righe[:1000]  # come Supabase: mai piu' di 1000 righe per richiesta
        if s.n:
            righe = righe[:s.n]
        return type("R", (), {"data": [dict(r) for r in righe]})()


class _Client:
    def __init__(s, db): s.db = db
    def table(s, nome): return _Query(s.db, nome)


def chiave(i):
    return str(uuid.UUID(int=i + 1))


# ---------------------------------------------------------------- 1. 2500 chat, protette anche oltre la millesima
PROGETTO_BLOCCATO, PROGETTO_LIBERO = chiave(900001), chiave(900002)
db = {
    "projects": [{"id": PROGETTO_BLOCCATO, "username": "eva", "name": "Segreto", "locked": True, "created_at": "2026-01-01"},
                 {"id": PROGETTO_LIBERO, "username": "eva", "name": "Casa", "locked": False, "created_at": "2026-01-02"}],
    "conversations": [], "messages": [],
}
attese = set()
for i in range(2500):
    riga = {"id": chiave(i), "username": "eva", "title": f"Chat {i}", "locked": i % 400 == 399, "project_id": None}
    if i % 700 == 650:
        riga["project_id"] = PROGETTO_BLOCCATO   # dentro un progetto protetto: protetta anche lei
    elif i % 700 == 100:
        riga["project_id"] = PROGETTO_LIBERO
    if riga["locked"] or riga["project_id"] == PROGETTO_BLOCCATO:
        attese.add(riga["id"])
    db["conversations"].append(riga)
db["conversations"].append({"id": chiave(5000), "username": "altra", "title": "Di un'altra", "locked": True, "project_id": None})
b = storage._BackendSupabase.__new__(storage._BackendSupabase)
b.client = _Client(db)

oltre = {c for c in attese if int(uuid.UUID(c)) > 1000}
ver(len(attese) == 9 and len(oltre) == 6, "la prova: 9 chat protette, 6 delle quali oltre la millesima", len(attese), len(oltre))
RICHIESTE.clear()
bloccate = b.conv_bloccate("eva")
ver(bloccate == attese, "le chat protette risultano tutte protette, anche oltre la millesima (prima solo le prime 1000)",
    len(bloccate), len(attese))
ver([r for r in RICHIESTE if r[0] == "conversations"] == [("conversations", 0, 999), ("conversations", 1000, 1999),
                                                         ("conversations", 2000, 2999)], "lette a pagine da 1000", RICHIESTE)
db_piccolo = {"projects": [], "conversations": db["conversations"][:30], "messages": []}
piccolo = storage._BackendSupabase.__new__(storage._BackendSupabase)
piccolo.client = _Client(db_piccolo)
RICHIESTE.clear()
piccolo.conv_bloccate("eva")
ver(len(RICHIESTE) == 2, "chi ha poche chat: le stesse due letture di prima, nessuna in piu'", RICHIESTE)

# La ricerca: trova nelle chat oltre la millesima, ma non in quelle protette.
libera_lontana, protetta_lontana = chiave(2400), chiave(2399)
ver(protetta_lontana in attese and libera_lontana not in attese, "la prova: due chat oltre la duemillesima, una protetta")
db["messages"] += [
    {"id": "m1", "conversation_id": libera_lontana, "content": "la ricetta della torta di mele", "created_at": "2026-12-01T10:00:00"},
    {"id": "m2", "conversation_id": protetta_lontana, "content": "la torta segreta della nonna", "created_at": "2026-12-02T10:00:00"},
    {"id": "m3", "conversation_id": chiave(3), "content": "una torta al cioccolato", "created_at": "2026-12-03T10:00:00"},
]
trovate = {t["conversation_id"] for t in b.cerca_messaggi("eva", "torta", limit=20)}
ver(trovate == {libera_lontana, chiave(3)}, "la ricerca trova la chat oltre la millesima e NON quella protetta dal PIN",
    trovate)
trovate = {t["conversation_id"] for t in b.cerca_messaggi("eva", "torta", limit=20, includi_bloccate=True)}
ver(trovate == {libera_lontana, protetta_lontana, chiave(3)}, "da dentro una chat protetta (col PIN) si trova anche quella")

# ---------------------------------------------------------------- 2. il database che sbaglia per un attimo
class _Orologio:
    def __getattr__(self, nome): return getattr(time, nome)
    def monotonic(self): return orologio[0]


storage.time = _Orologio()
mia, non_mia = chiave(7), chiave(5000)


def leggi(funzione, *argomenti):
    RICHIESTE.clear()
    registro = io.StringIO()
    with contextlib.redirect_stderr(registro):
        esito = funzione(*argomenti)
    return esito, len(RICHIESTE), registro.getvalue()


esito, richieste, registro = leggi(b.ottieni_conversazione, "eva", mia)
ver(esito and esito["title"] == "Chat 7" and richieste == 1 and not registro, "una chat che c'e': una lettura sola")
GUASTI.update(n=1, lento=False)
esito, richieste, registro = leggi(b.ottieni_conversazione, "eva", mia)
ver(esito and esito["title"] == "Chat 7" and richieste == 2, "errore passeggero: si riprova e la chat si trova (prima: «non c'e'»)",
    esito, richieste)
GUASTI.update(n=2, lento=False)
esito, richieste, registro = leggi(b.ottieni_conversazione, "eva", mia)
ver(esito is None and richieste == 2 and "conversations" in registro and "non risponde" in registro,
    "il database proprio non risponde: due tentativi, poi resta scritto nei log (prima l'errore spariva)", richieste, registro)
GUASTI.update(n=5, lento=True)
esito, richieste, registro = leggi(b.ottieni_conversazione, "eva", mia)
ver(esito is None and richieste == 1 and registro, "un errore arrivato dopo una lunga attesa non raddoppia l'attesa", richieste)
GUASTI.update(n=0, lento=False)
esito, richieste, _ = leggi(b.ottieni_conversazione, "eva", non_mia)
ver(esito is None and richieste == 1, "la chat di un'altra persona non si legge")
for scritto_male in ("", "abc", "123", "../x", None, "'; drop table conversations; --"):
    esito, richieste, registro = leggi(b.ottieni_conversazione, "eva", scritto_male)
    ver(esito is None and richieste == 0 and not registro, f"identificativo scritto male ({scritto_male!r}): non si chiede al database")
esito, richieste, _ = leggi(b.ottieni_progetto, "eva", PROGETTO_LIBERO)
ver(esito and esito["name"] == "Casa" and richieste == 1, "un progetto che c'e'")
GUASTI.update(n=1, lento=False)
esito, richieste, _ = leggi(b.ottieni_progetto, "eva", PROGETTO_LIBERO)
ver(esito and esito["name"] == "Casa" and richieste == 2, "anche per i progetti l'errore passeggero si riprova")
esito, richieste, _ = leggi(b.ottieni_progetto, "altra", PROGETTO_LIBERO)
ver(esito is None, "il progetto di un'altra persona non si legge")
storage.time = time

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
