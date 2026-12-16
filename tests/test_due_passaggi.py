import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI_DIR=tempfile.mkdtemp())
from fastapi.testclient import TestClient
from app import due_passaggi as d, main, preferenze
from app import users as _utenti; _utenti.registra("prova", "prova@example.com", "prova-12345", confermata=True)  # account di prova
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
# Vettore ufficiale RFC 6238 (SHA1, tempo 59 s).
ok(d._codice("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", 59 // 30) == "287082", "codici uguali a quelli delle app")
entra = lambda c, **x: c.post("/login", data={"username": "prova", "password": "prova-12345", **x}, follow_redirects=False)
c = TestClient(main.app); c.__enter__()  # l'avvio crea l'account di prova
ok(entra(c).status_code == 303, "senza due passaggi si entra come prima")
ok(c.post("/api/due-passaggi/inizia", json={"password": "sbagliata"}).status_code != 200, "serve la password per attivare")
segreto = c.post("/api/due-passaggi/inizia", json={"password": "prova-12345"}).json()["segreto"]
ok(entra(TestClient(main.app)).status_code == 303, "finché non confermi non è attivo")
adesso = lambda passo=0: d._codice(segreto, int(time.time() // 30) + passo)
recuperi = c.post("/api/due-passaggi/conferma", json={"codice": adesso(-1)}).json()["recuperi"]
ok(len(recuperi) == 8 and c.get("/api/due-passaggi").json()["attivo"], "confermato: 8 codici di riserva")
r = entra(TestClient(main.app))
ok(r.status_code == 401 and 'name="codice"' in r.text and 'value="prova"' in r.text, "solo password: chiede il codice")
ok(entra(TestClient(main.app), codice="000000").status_code == 401, "codice sbagliato: fuori")
buono = adesso()
ok(entra(TestClient(main.app), codice=buono).status_code == 303, "codice giusto: dentro")
ok(entra(TestClient(main.app), codice=buono).status_code == 401, "lo stesso codice non vale due volte")
ok(entra(TestClient(main.app), codice=recuperi[0]).status_code == 303, "codice di riserva")
ok(entra(TestClient(main.app), codice=recuperi[0]).status_code == 401, "riserva usata una volta sola")
ok("_2fa" not in c.get("/api/preferenze").text and segreto not in c.get("/api/preferenze").text, "il segreto non esce dalle preferenze")
preferenze.azzera("prova")
ok(d.attivo("prova"), "azzerare le preferenze non lo spegne")
ok(c.post("/api/due-passaggi/spegni", json={"password": "prova-12345", "codice": recuperi[1]}).status_code == 200 and not d.attivo("prova"), "si spegne con password e codice")
