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
# Chat col PIN, documenti e foto: dal primo messaggio solo a chi non addestra, senza spegnere la ricerca sul web (26/12/2026).
def visto(testo="spiegami bene questa cosa", history=(), **k):
    preso = {}
    async def finta(messages, model, tools=None):
        preso.setdefault("riservato", ai_router._dati_riservati(messages))
        preso.setdefault("web", any(t["function"]["name"] == "ricerca_web" for t in tools or []))
        return {"choices": [{"message": {"role": "assistant", "content": "Ecco la spiegazione."}}]}
    async def fai():
        ai_router._RISERVATO.set(False)
        await ai_router.chat_completion(list(history), testo, username="prova_riservato", **k)
    vecchia, ai_router._chiama_con_riserve = ai_router._chiama_con_riserve, finta
    try:
        asyncio.run(fai())
    finally:
        ai_router._chiama_con_riserve = vecchia
    return preso
ver(visto()["riservato"] is False, "un messaggio normale resta a tutte le AI")
p = visto(conv_protetta=True)
ver(p["riservato"] is True and p["web"], "chat col PIN: solo chi non addestra, e la ricerca resta")
ver(visto(allegati=True)["riservato"] is True, "un documento in questa chat")
ver(visto(history=[{"role": "user", "content": "![referto.pdf](/media/x.pdf) che dice?"}, {"role": "assistant", "content": "Dice questo."}])["riservato"] is True, "un documento mandato prima")
ver(visto(history=[{"role": "user", "content": "![Vocale 7s.weba](/media/x.weba)"}, {"role": "assistant", "content": "Va bene."}])["riservato"] is False, "un vocale e' un messaggio, non un documento")
# Il modello piu' forte: mai per Gratis, ne' nei lavori col loro prezzo. Quanto, piano per piano: test_modelli_per_piano.py
from app import crediti, provider_claude
for chi, atteso in (({"piano": "max"}, True), ({"piano": "pro"}, True), ({"piano": "plus"}, True), ({"piano": "plus", "non_pagante": True}, False), ({"piano": "gratis"}, False), ({"piano": "gratis", "senza_limiti": True}, True), ({"piano": "max", "prezzo": True}, False), (None, False)):
    segno = crediti._UTENTE.set(chi)
    ver(crediti.puo_il_piu_forte() is atteso, f"il modello piu' forte: {chi}")
    crediti._UTENTE.reset(segno)
ver(provider_claude._prezzi(False, True)[:2] == (8, 40) and provider_claude._prezzi(False, False)[:2] == (4, 20) and provider_claude.quale_modello(False, True) == "claude-fable-5-2"
    and provider_claude.quale_modello(True, True) == provider_claude.quale_modello(True, False), "ogni modello col suo prezzo, e il veloce resta veloce")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
