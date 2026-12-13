import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import json
import os
import sys

sys.path.insert(0, str(RADICE))

os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["ADMIN1_USERNAME"] = "lorenzo.cruciani"
os.environ["ADMIN1_PASSWORD_HASH"] = "x"
os.environ["ADMIN2_USERNAME"] = "gianluca.neroni"
os.environ["ADMIN2_PASSWORD_HASH"] = "x"
os.environ["SITE_URL"] = "http://127.0.0.1:8125"
os.environ["OPENROUTER_API_KEY"] = "proxy-injected"

import uvicorn

from app import ai_router, main, users


MD = """# Titolo grande

Testo con **grassetto**, *corsivo*, `codice` e un [link](https://example.com) e https://nudo.example.org/x.

- primo
- secondo

1. uno
2. due

> una citazione

| A | B |
|---|---|
| 1 | 2 |

```python
print("ciao")
```

<script>window.__xss=1</script> <img src=x onerror="window.__xss=2"> [brutto](javascript:alert(1))"""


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
    if isinstance(ultimo, str) and ultimo.lower().startswith("ricorda"):
        return _tool_call("ricorda_informazione", {"testo": ultimo[8:].strip() or "un fatto"})
    if isinstance(ultimo, str) and "markdown" in ultimo.lower():
        return {"choices": [{"message": {"role": "assistant", "content": MD}}]}
    if isinstance(ultimo, str) and "immagine" in ultimo.lower():
        return _tool_call("genera_immagine", {"prompt": "a red sports car on a mountain road, sunny, photorealistic"})
    return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}


ai_router._chiama_openrouter = _stub

main._semina_sviluppatori()
users.imposta_password("lorenzo.cruciani", "testpass")

uvicorn.run(main.app, host="127.0.0.1", port=8125, log_level="warning")
