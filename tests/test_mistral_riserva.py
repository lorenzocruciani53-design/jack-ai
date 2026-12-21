"""Mistral come prima riserva gratuita (21/12/2026): c'e' con la chiave, viene prima delle altre riserve e riceve
id delle chiamate agli strumenti che accetta (9 lettere e cifre). Si lancia con:
python tests/esegui_tutti.py test_mistral_riserva"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
for nome in ("OPENROUTER_API_KEY", "GROQ_API_KEY", "NVIDIA_NIM_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID",
             "GOOGLE_API_KEY", "SUPABASE_URL", "SUPABASE_KEY", "ANTHROPIC_API_KEY"):
    os.environ[nome] = ""
os.environ["MISTRAL_API_KEY"] = "chiave-di-prova"
os.environ["GROQ_API_KEY"] = "chiave-di-prova"

import asyncio  # noqa: E402
import re  # noqa: E402

import httpx  # noqa: E402

from app import ai_router, config, provider_ai, uso_gratis  # noqa: E402

ok = True


def ver(cond, nome, extra=""):
    global ok
    print("OK  " if cond else "FAIL", nome, "" if cond else extra)
    ok &= bool(cond)


ver(not config.SUPABASE_URL, "prova senza il database vero")
ver([p.id for p in ai_router._servizi_di_riserva()][:2] == ["mistral", "groq"], "Mistral e' la prima riserva",
    str([p.id for p in ai_router._servizi_di_riserva()]))
ver("mistral" in uso_gratis.capacita(), "il contatore del Gratis conta anche Mistral")

messaggi = [
    {"role": "user", "content": "che ore sono?"},
    {"role": "assistant", "content": "", "tool_calls": [
        {"id": "call_0123456789abcdef", "type": "function", "function": {"name": "ora", "arguments": "{}"}}]},
    {"role": "tool", "tool_call_id": "call_0123456789abcdef", "content": "12:00"},
]
visto = {}


async def finto_post(self, url, json=None, headers=None):
    visto.update(url=url, corpo=json)
    return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "Sono le 12."},
                                                   "finish_reason": "stop"}]}, request=httpx.Request("POST", url))

httpx.AsyncClient.post = finto_post
mistral = next(p for p in provider_ai.PROVIDERS if p.id == "mistral")
risposta = asyncio.run(provider_ai.chiama(mistral, messaggi, "mistral-medium-latest", None))
mandati = visto["corpo"]["messages"]
id_chiamata = mandati[1]["tool_calls"][0]["id"]
ver(visto["url"] == "https://api.mistral.ai/v1/chat/completions", "chiama l'indirizzo di Mistral", visto.get("url"))
ver(re.fullmatch(r"[A-Za-z0-9]{9}", id_chiamata) and mandati[2]["tool_call_id"] == id_chiamata,
    "l'id della chiamata e' di 9 lettere e cifre, uguale nella risposta dello strumento", str(mandati))
ver(messaggi[1]["tool_calls"][0]["id"] == "call_0123456789abcdef", "i messaggi originali non cambiano")
ver(provider_ai.testo_risposta(risposta) == "Sono le 12.", "la risposta arriva")
groq = next(p for p in provider_ai.PROVIDERS if p.id == "groq")
asyncio.run(provider_ai.chiama(groq, messaggi, "qwen/qwen3.8-27b", None))
ver(visto["corpo"]["messages"][1]["tool_calls"][0]["id"] == "call_0123456789abcdef", "agli altri servizi id come prima")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
