import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")  # Niente database vero nelle prove
import gzip, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config, copia
config.DATI_LOCALI_DIR = tempfile.mkdtemp()
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))

class Q:
    def __init__(self, r): self.r = r
    def select(self, *_): return self
    def range(self, a, b): self.a, self.b = a, b; return self
    def execute(self): self.data = self.r[self.a:self.b + 1]; return self
class Finto:
    def table(self, n):
        if n == "condivisioni": raise RuntimeError("manca")
        return Q([{"n": i} for i in range(2300 if n == "messages" else 2)])

ok(copia.fai() is None, "senza database non si fa niente")
cartella = copia.cartella(); cartella.mkdir(parents=True)
for i in range(20): (cartella / f"jack-2020-01-{i+1:02d}.json.gz").write_bytes(b"x")
f = copia.fai(Finto())
d = json.load(gzip.open(f, "rt", encoding="utf-8"))
ok(len(d["tabelle"]["messages"]) == 2300 and d["mancanti"] == ["condivisioni"], "tutte le righe, a pagine; una tabella mancante non blocca")
ok(len(list(cartella.glob("jack-*.json.gz"))) == copia.DA_TENERE and f.exists(), "restano le ultime copie")
ok(copia.fai(Finto()) is None, "una sola al giorno")
