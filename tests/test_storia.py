import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router as r
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
corta = [{"role": "user", "content": "ciao"}, {"role": "assistant", "content": "ehi"}]
ok(r.compatta_storia(corta) is corta, "una chat normale resta com'è")
lunga = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"{i} " + "x" * 3000} for i in range(200)]
c = r.compatta_storia(lunga)
ok(sum(len(m["content"]) for m in c) <= r.STORIA_MASSIMA, "una chat enorme sta nel limite")
ok(c[-r._INTERI:] == lunga[-r._INTERI:], "gli ultimi messaggi restano interi")
ok(len(c) > r._INTERI and c[0]["content"].endswith("[…]"), "dei vecchi resta l'inizio")
ok(lunga[0]["content"].endswith("x"), "la cronologia salvata non viene toccata")
