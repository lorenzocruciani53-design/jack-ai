import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")  # Niente database vero nelle prove
import os
import sys

sys.path.insert(0, "/home/user/jack-ai")
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["ADMIN1_USERNAME"] = "lorenzo.cruciani"
os.environ["ADMIN1_PASSWORD_HASH"] = "x"
os.environ["ADMIN2_USERNAME"] = "gianluca.neroni"
os.environ["ADMIN2_PASSWORD_HASH"] = "x"
os.environ["SITE_URL"] = "http://127.0.0.1:8131"
os.environ["OPENROUTER_API_KEY"] = "chiave-finta"
os.environ["DATI_LOCALI"] = "0"

import uvicorn

from app import ai_router, main, users

ai_router.OPENROUTER_URL = "http://127.0.0.1:8130/chat/completions"
main._semina_sviluppatori()
users.imposta_password("lorenzo.cruciani", "testpass")
uvicorn.run(main.app, host="127.0.0.1", port=int(os.environ.get("PORTA", "8131")), log_level="warning")
