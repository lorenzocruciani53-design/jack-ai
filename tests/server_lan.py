import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")  # Niente database vero nelle prove
import os, sys
sys.path.insert(0, "/home/user/jack-ai")
os.makedirs("/tmp/jacklan", exist_ok=True); os.chdir("/tmp/jacklan")
os.environ.update(SECRET_KEY="t", ADMIN1_USERNAME="lorenzo.cruciani", ADMIN1_PASSWORD_HASH="x", ADMIN2_USERNAME="gianluca.neroni",
                  ADMIN2_PASSWORD_HASH="x", SITE_URL="http://x", OPENROUTER_API_KEY="k", DATI_LOCALI="1",
                  DATI_LOCALI_DIR="/tmp/jacklan/dati", JACK_ASCOLTO="0.0.0.0", JACK_PORTA="8132")
import uvicorn
from app import ai_router, main, users
async def _stub(messages, model, tools):
    return {"choices": [{"message": {"role": "assistant", "content": "ok dal telefono"}}]}
ai_router._chiama_openrouter = _stub
main._semina_sviluppatori(); users.imposta_password("lorenzo.cruciani", "testpass")
uvicorn.run(main.app, host="0.0.0.0", port=8132, log_level="warning")
