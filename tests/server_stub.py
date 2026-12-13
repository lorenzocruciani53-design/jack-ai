import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")  # Niente database vero nelle prove
import json
import os
import sys

sys.path.insert(0, "/home/user/jack-ai")

os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["ADMIN1_USERNAME"] = "lorenzo.cruciani"
os.environ["ADMIN1_PASSWORD_HASH"] = "x"
os.environ["ADMIN2_USERNAME"] = "gianluca.neroni"
os.environ["ADMIN2_PASSWORD_HASH"] = "x"
os.environ["SITE_URL"] = "http://127.0.0.1:8124"
os.environ["OPENROUTER_API_KEY"] = "proxy-injected"

import uvicorn

from app import ai_router, main, users


def _tool_call(nome, argomenti):
    return {"choices": [{"message": {"role": "assistant", "content": None,
            "tool_calls": [{"id": "c1", "function": {"name": nome, "arguments": json.dumps(argomenti)}}]}}]}


async def _stub(messages, model, tools):
    if any(m.get("role") == "tool" for m in messages):
        return {"choices": [{"message": {"role": "assistant", "content": "Ecco l'immagine che hai chiesto!"}}]}
    # titolo
    sys_txt = messages[0].get("content", "") if messages else ""
    if "titolo" in sys_txt.lower():
        return {"choices": [{"message": {"role": "assistant", "content": "Immagine macchina"}}]}
    ultimo = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
    if isinstance(ultimo, str) and "immagine" in ultimo.lower():
        return _tool_call("genera_immagine", {"prompt": "a red sports car on a mountain road, sunny, photorealistic"})
    return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}


ai_router._chiama_openrouter = _stub

main._semina_sviluppatori()
users.imposta_password("lorenzo.cruciani", "testpass")

uvicorn.run(main.app, host="127.0.0.1", port=8124, log_level="warning")
