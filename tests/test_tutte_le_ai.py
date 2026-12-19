"""Tutte le AI in una: il nome dell'AI che ha risposto (salvato con la risposta), la scelta del modello
per i testi da scrivere bene e «Confronta» (la stessa domanda a un'AI di un'altra famiglia). AI finte:
nessuna quota vera consumata."""
import pathlib as _pl
import os
import sys

RADICE = _pl.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="finta", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="finta",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", DATI_LOCALI="",
                  SECRET_KEY="k", OPENROUTER_API_KEY="finta", JACK_PERSONALE="", JACK_SFONDO="")
sys.path.insert(0, str(RADICE))
import asyncio
import httpx
from app import ai_router, main, provider_ai, users, storage

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


# --- nomi delle AI
ver(ai_router.nome_ai("nvidia/nemotron-3.5-lightning:free") == "NVIDIA Nemotron", "nome: Nemotron")
ver(ai_router.nome_ai("openai/gpt-oss-120b") == "OpenAI GPT-OSS", "nome: gpt-oss")
ver(ai_router.nome_ai("models/gemini-3.8-flash") == "Google Gemini", "nome: Gemini")
ver(ai_router.nome_ai("claude") == "Claude Opus 5.5", "nome: Claude")
ver(ai_router.nome_ai("") == "", "nome vuoto")

# --- scelta del modello
ver(ai_router.scegli_modello("ciao come stai") == ai_router.MODELLO_GENERICO, "chiacchiera: modello veloce")
ver(ai_router.scegli_modello("scrivimi una lettera di presentazione per un lavoro") == ai_router.MODELLO_FORTE,
    "lettera da scrivere: modello grande")
ver(ai_router.scegli_modello("traduci questo testo in inglese: buongiorno a tutti") == ai_router.MODELLO_FORTE,
    "traduzione: modello grande")
ver(ai_router.scegli_modello("che tempo fa a Roma?") == ai_router.MODELLO_GENERICO, "domanda semplice: veloce")

# --- chat: il nome dell'AI arriva e resta salvato
async def finto_openrouter(messages, model, tools):
    ai_router._segna_ai("nvidia/nemotron-3.5-lightning:free")
    s = str(messages[0].get("content", "")).lower()
    return {"choices": [{"message": {"role": "assistant", "content": "Titolo" if "titolo" in s[:200] else "Roma e' la capitale."}}]}

ai_router._chiama_openrouter = finto_openrouter
chiesti = []


async def finto_chiama(provider, messages, model, tools, timeout=120, extra=None):
    chiesti.append((provider.id, model))
    if provider.id == "groq" and model == "openai/gpt-oss-120b" and len(chiesti) == 1:
        raise httpx.HTTPStatusError("pieno", request=httpx.Request("POST", "http://x"),
                                    response=httpx.Response(429, request=httpx.Request("POST", "http://x")))
    return {"choices": [{"message": {"role": "assistant", "content": f"Risposta di {model}"}}]}

provider_ai.chiama = finto_chiama


async def prova():
    users.registra("confronto", "confronto@example.com", "password-lunga-1", confermata=True)
    t = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=t, base_url="http://t") as c:
        r = await c.post("/login", data={"username": "confronto", "password": "password-lunga-1"})
        ver(r.status_code == 303, "login")
        r = await c.post("/api/chat", data={"message": "qual e' la capitale d'Italia?"})
        dati = r.json()
        ver("ai" not in dati and "Nemotron" not in r.text, "nell'app non si dice quale AI ha risposto", dati)
        cid = dati["conversation_id"]
        msgs = storage.tutti_messaggi(cid)
        ver(msgs[1].get("extra", {}).get("ai") == "NVIDIA Nemotron", "ma resta salvato sul server", msgs[1])
        r = await c.get(f"/api/conversations/{cid}/messages")
        ver(r.status_code == 200 and "Nemotron" not in r.text, "e non arriva al browser riaprendo la chat", r.text[:300])

        # Confronta: gpt-oss e' pieno (429) -> passa a Gemini, mai alla stessa famiglia di chi ha risposto
        r = await c.post("/api/chat/confronta", json={"conversation_id": cid, "indice": 1})
        esito = r.json()
        ver(r.status_code == 200 and "ai" not in esito and "gemini" in esito.get("testo", ""),
            "Confronta: risponde un'altra AI (la prima piena, la successiva)", (r.status_code, esito, chiesti))
        ver(all("nemotron" not in m for _, m in chiesti), "non chiede alla stessa AI che ha risposto", chiesti)
        r = await c.post("/api/chat/confronta", json={"conversation_id": cid, "indice": 0})
        ver(r.status_code == 400, "sulla domanda (non una risposta) non si confronta")
        r = await c.post("/api/chat/confronta", json={"conversation_id": "non-esiste", "indice": 1})
        ver(r.status_code == 404, "chat che non c'e': 404")
        anon = httpx.AsyncClient(transport=t, base_url="http://t")
        r = await anon.post("/api/chat/confronta", json={"conversation_id": cid, "indice": 1})
        ver(r.status_code == 401, "senza accesso: 401")
        await anon.aclose()

        # Nessuna AI libera: errore chiaro e il credito torna
        async def tutte_giu(*a, **k):
            raise httpx.ConnectError("giu")
        provider_ai.chiama = tutte_giu
        r = await c.post("/api/chat/confronta", json={"conversation_id": cid, "indice": 1})
        ver(r.status_code == 502 and "riprova" in r.json().get("error", ""), "nessuna AI libera: lo dice", r.text)

asyncio.run(prova())

# --- pagina
chat_js = "".join((RADICE / "static" / f).read_text(encoding="utf-8")
                  for f in ("chat-base.js", "chat-messaggi.js", "chat-invio.js"))
ver("/api/chat/confronta" in chat_js and "confrontaRisposta" in chat_js, "la pagina ha il pulsante Confronta")
ver("ai-risposta" not in chat_js and "Risposta di" not in chat_js and "Secondo parere" in chat_js, "la pagina non nomina altre AI")
ui = chat_js + "".join((RADICE / "static" / f).read_text(encoding="utf-8") for f in ("impostazioni.js", "novita.js"))
import re as _re
ui = "\n".join(r for r in ui.splitlines() if not r.strip().startswith("//"))  # i commenti l'utente non li vede
ver(not _re.search(r"Claude Opus|Gemini|OpenAI|Nemotron|OpenRouter|Claude Code", ui), "nessun nome di altre AI nell'interfaccia",
    _re.findall(r".{40}(?:Claude Opus|Gemini|OpenAI|Nemotron|OpenRouter|Claude Code).{20}", ui)[:5])
ver("Non nominare mai i modelli" in ai_router.SYSTEM_PROMPT, "Jack non dice su che modelli si basa")
ver('id: "tutte-le-ai-confronta"' in (RADICE / "static" / "novita.js").read_text(encoding="utf-8"), "passo novita'")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
