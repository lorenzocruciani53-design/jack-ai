import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import json, os, sys, shutil
from pathlib import Path
sys.path.insert(0, str(RADICE))
base = Path(str(TEMP / "jackpc")); shutil.rmtree(base, ignore_errors=True); base.mkdir()
docs = base / "Documenti"; docs.mkdir(); (docs / "voti.txt").write_text("Matematica: 6\nItaliano: 7\n")
os.chdir(base)
os.environ.update(SECRET_KEY="t", ADMIN1_USERNAME="lorenzo.cruciani", ADMIN1_PASSWORD_HASH="x", ADMIN2_USERNAME="gianluca.neroni",
                  ADMIN2_PASSWORD_HASH="x", SITE_URL="http://127.0.0.1:8126", OPENROUTER_API_KEY="x", DATI_LOCALI="1", DATI_LOCALI_DIR=str(base / "dati"))
import uvicorn
from app import ai_router, main, users, pc
LOG = base / "lanciati.log"
pc._lancia = lambda a: LOG.open("a").write(json.dumps(a) + "\n")
pc._apri_con_sistema = lambda x: LOG.open("a").write(json.dumps(["sistema", x]) + "\n")
cd = base / "chrome"; cd.mkdir(); (cd / "Local State").write_text(json.dumps({"profile": {"info_cache": {"Profile 1": {"name": "Lorenzo", "user_name": "lorenzo@example.com"}}}}))
pc._eseguibile_browser = lambda k: "/bin/chrome" if k == "chrome" else None
pc._dir_dati_browser = lambda k: cd if k == "chrome" else None
def tc(n, **a): return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [{"id": f"c{abs(hash(json.dumps(a)))}", "function": {"name": n, "arguments": json.dumps(a)}}]}}]}
def tx(t): return {"choices": [{"message": {"role": "assistant", "content": t}}]}
async def stub(messages, model, tools):
    if "titolo brevissimo" in (messages[0].get("content", "") if messages else ""): return tx("Voti scuola")
    ultimo = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
    n = sum(1 for m in messages if m.get("role") == "tool")
    if "modifica" in ultimo.lower():
        return [tc("pc_cerca_file", nome="voti"), tc("pc_leggi_file", percorso=str(docs / "voti.txt")),
                tc("pc_modifica_file", percorso=str(docs / "voti.txt"), cerca="Matematica: 6", sostituisci="Matematica: 8"),
                tx("Fatto: ho alzato il voto di matematica a 8.")][min(n, 3)]
    if "chrome" in ultimo.lower():
        return [tc("pc_elenca_browser"), tc("pc_apri_url", cerca="offerte lavoro", browser="chrome", profilo="Lorenzo"), tx("Ho aperto Chrome con il tuo account e cercato le offerte.")][min(n, 2)]
    return tx("ok")
ai_router._chiama_openrouter = stub
main._semina_sviluppatori(); users.imposta_password("lorenzo.cruciani", "testpass")
uvicorn.run(main.app, host="127.0.0.1", port=8126, log_level="warning")
