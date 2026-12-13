"""Finto OpenRouter con streaming SSE (porta 8130) per provare il lettore di flussi di Jack."""
import asyncio
import json

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI()
LOG = []


def sse(obj):
    return f"data: {json.dumps(obj)}\n\n"


def chunk(content=None, tool_calls=None):
    d = {}
    if content is not None:
        d["content"] = content
    if tool_calls is not None:
        d["tool_calls"] = tool_calls
    return sse({"choices": [{"delta": d}]})


@app.get("/log/reset")
async def reset():
    LOG.clear()
    return "ok"


@app.get("/log")
async def log():
    return LOG


@app.post("/chat/completions")
async def completions(req: Request):
    body = await req.json()
    msgs = body["messages"]
    ultimo_utente = next((m["content"] for m in reversed(msgs) if m.get("role") == "user"), "")
    LOG.append({"model": body["model"], "stream": bool(body.get("stream")), "tools": bool(body.get("tools")),
                "detto": str(ultimo_utente)})
    # Il primo modello provato per un messaggio: quello che i casi di ripiego fanno fallire.
    primo = sum(x["detto"] == str(ultimo_utente) for x in LOG) == 1
    sistema = msgs[0].get("content", "") if msgs else ""
    ultimo = next((m["content"] for m in reversed(msgs) if m.get("role") == "user"), "")
    ultimo = ultimo if isinstance(ultimo, str) else ""
    if "genera un titolo" in str(sistema).lower() and not body.get("stream"):
        return {"choices": [{"message": {"role": "assistant", "content": "Saluto di prova"}}]}
    if "limitegiorno" in ultimo:
        return JSONResponse({"error": {"message": "free-models-per-day limit"}}, status_code=429)
    if "tuttigiu" in ultimo:
        return JSONResponse({"error": {"message": "boom"}}, status_code=503)
    if ("ratelimit" in ultimo or "giu503" in ultimo) and primo:
        return JSONResponse({"error": {"message": "rate"}}, status_code=429 if "ratelimit" in ultimo else 503)
    if "provamodello" in ultimo or "ratelimit" in ultimo or "giu503" in ultimo:
        if body.get("stream"):
            async def g():
                yield chunk("Risposta da " + body["model"])
                yield "data: [DONE]\n\n"
            return StreamingResponse(g(), media_type="text/event-stream")
        return {"choices": [{"message": {"role": "assistant", "content": "Risposta da " + body["model"]}}]}
    if "errore429" in ultimo:
        return JSONResponse({"error": {"message": "rate"}}, status_code=429)
    ha_tool = any(m.get("role") == "tool" for m in msgs)

    if not body.get("stream"):
        return {"choices": [{"message": {"role": "assistant", "content": "risposta non in streaming"}}]}

    async def gen():
        if "ricorda" in ultimo and not ha_tool:
            yield chunk("Mi segno questo… ")
            await asyncio.sleep(0.05)
            yield chunk(tool_calls=[{"index": 0, "id": "call_x", "function": {"name": "ricorda_informazione", "arguments": ""}}])
            yield chunk(tool_calls=[{"index": 0, "function": {"arguments": '{"testo": "Lo'}}])
            yield chunk(tool_calls=[{"index": 0, "function": {"arguments": 'renzo ama il tè"}'}}])
            yield "data: [DONE]\n\n"
            return
        if "conto" in ultimo or "ora e data" in ultimo or "meteo" in ultimo:
            nome, arg = ("calcola", '{"espressione": "12*12+sqrt(16)"}') if "conto" in ultimo else (("data_ora", '{"fuso": "Asia/Tokyo"}') if "ora e data" in ultimo else ("meteo", '{"luogo": "Roma"}'))
            if not ha_tool:
                yield chunk(tool_calls=[{"index": 0, "id": "c9", "function": {"name": nome, "arguments": arg}}])
                yield "data: [DONE]\n\n"
                return
            tool = next(m["content"] for m in reversed(msgs) if m.get("role") == "tool")
            yield chunk("TOOL:" + tool)
            yield "data: [DONE]\n\n"
            return
        if "lento" in ultimo:
            for i in range(60):
                yield chunk(f"parola{i} ")
                await asyncio.sleep(0.1)
            yield "data: [DONE]\n\n"
            return
        if "silenzio" in ultimo:
            await asyncio.sleep(8)
            yield chunk("tardi")
            yield "data: [DONE]\n\n"
            return
        if "midstream" in ultimo:
            yield chunk("Inizio ")
            yield sse({"error": {"message": "boom"}})
            return
        testo = "Fatto, ho salvato." if ha_tool else "Ciao, **mondo**! "
        for pezzo in [testo[i:i + 4] for i in range(0, len(testo), 4)]:
            yield chunk(pezzo)
            await asyncio.sleep(0.02)
        yield ": keepalive\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


uvicorn.run(app, host="127.0.0.1", port=8130, log_level="warning")
