"""Il blocco «riservato»: con dati di posta o del Team, OpenRouter con data_collection deny e niente riserve che addestrano."""
import asyncio, os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update({"SUPABASE_URL": "", "SUPABASE_KEY": "", "DATI_LOCALI": "", "OPENROUTER_API_KEY": "finta", "SECRET_KEY": "t"})
from app import ai_router, config, connettori_strumenti, team_jack, provider_ai
config.OPENROUTER_API_KEY = "finta"
visti = []
class Finto:
    def __init__(self, *a, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def post(self, url, json=None, headers=None):
        visti.append(json)
        class R:
            status_code = 200
            def raise_for_status(self): pass
            def json(self): return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
        return R()
ai_router.httpx.AsyncClient = Finto
nome = sorted(connettori_strumenti.NOMI)[0]
normale = [{"role": "user", "content": "ciao"}]
con_posta = [{"role": "user", "content": "leggi la posta"},
             {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function", "function": {"name": nome, "arguments": "{}"}}]},
             {"role": "tool", "tool_call_id": "1", "content": "mail"}]
dopo = [{"role": "assistant", "content": "la mail dice...", "riservato": True}, {"role": "user", "content": "e poi?"}]
ok = True
def ver(c, n):
    global ok
    print(("OK   " if c else "FAIL ") + n); ok &= bool(c)
asyncio.run(ai_router._chiama_modello(normale, "m:free", None))
ver("provider" not in visti[-1], "messaggio normale: nessun vincolo")
asyncio.run(ai_router._chiama_modello(con_posta, "m:free", None))
ver(visti[-1].get("provider") == {"data_collection": "deny"}, "dopo uno strumento di posta: data_collection deny")
asyncio.run(ai_router._chiama_modello(dopo, "m:free", None))
ver(visti[-1].get("provider") == {"data_collection": "deny"} and all("riservato" not in m for m in visti[-1]["messages"]),
    "messaggi dopo (segno salvato): ancora deny, e il segno non parte")
ver(ai_router._dati_riservati([{"role": "assistant", "tool_calls": [{"function": {"name": sorted(team_jack.NOMI)[0]}}]}]), "strumento del Team")
# La strada vera: il messaggio salvato col segno, riletto dal database e preparato come fa la chat (riassunto_chat.prepara).
# Prima il segno si perdeva proprio li', e questo test (con una lista scritta a mano) non se ne accorgeva.
from app import riassunto_chat, storage
conv = storage.crea_conversazione("prova_riservato")["id"]
storage.salva_messaggio(conv, "user", "leggi la posta")
storage.salva_messaggio(conv, "assistant", "la mail dice...", None, {"riservato": True})
storia = riassunto_chat.prepara(storage.messaggi_per_ai(conv))[0]
asyncio.run(ai_router._chiama_modello([*storia, {"role": "user", "content": "e poi?"}], "m:free", None))
ver(visti[-1].get("provider") == {"data_collection": "deny"} and all("riservato" not in m for m in visti[-1]["messages"]),
    "messaggio dopo, dalla strada vera (database e storia preparata): ancora deny")
async def servizio():
    tok = ai_router._RISERVATO.set(False)
    async def finta(messages, model, tools=None):
        visti.append({"riservato": ai_router._dati_riservati(messages)})
        return {"choices": [{"message": {"content": "x"}}]}
    vecchia = ai_router._chiama_con_riserve
    ai_router._chiama_con_riserve = finta
    try:
        await ai_router.chiamata_di_servizio(normale, riservata=True)
        a = visti[-1]["riservato"]
        await ai_router.chiamata_di_servizio(normale)
        b = visti[-1]["riservato"]
    finally:
        ai_router._chiama_con_riserve = vecchia
    return a, b
a, b = asyncio.run(servizio())
ver(a and not b, "chiamata di servizio del Team riservata, le altre no")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
