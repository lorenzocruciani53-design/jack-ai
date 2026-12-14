# Jack sul PC: finisce il lavoro, non si ferma a chiedere il via, non resta sui modelli lenti.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", JACK_SENZA_CORNICE="1")  # Niente servizi veri nelle prove
import asyncio, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router as r, pc


def ok(c, m):
    print("OK  " if c else "FAIL", m, flush=True)
    if not c:
        sys.exit(1)


s = {"pc_attivo": True}
ok(r._chiede_il_via(s, "Ho trovato il file. Vuoi che lo apra?") and r._chiede_il_via(s, "Posso procedere?"), "chiedere il via: si riprende")
ok(not r._chiede_il_via(s, "A quale cartella ti riferisci?") and not r._chiede_il_via(s, "Il pagamento è di 20 €. Procedo?"), "domande vere e pagamenti restano")
ok(pc.azioni_chieste("pubblica il post") == {"pubblica"} and pc.azioni_chieste("butta i doppioni") == {"cestino"}, "capisce cosa ha chiesto")
ok(not pc.azioni_chieste("non eliminare niente, guarda soltanto"), "il «non» vale")
ok(pc.coperta("pc_gestisci_file", {"operazione": "cestino"}, {"cestino"}), "cestino chiesto: senza domande")
ok(not pc.coperta("pc_clicca_elemento", {"nome": "Elimina account"}, {"cestino"})
   and not pc.coperta("pc_clicca_elemento", {"nome": "Paga ora"}, {"invio", "pubblica", "cestino"}), "eliminare un account e pagare no")

# richiesta ridotta per il servizio rapido
passi = []
for i in range(6):
    passi += [{"role": "assistant", "content": "", "tool_calls": [{"id": str(i)}]}, {"role": "tool", "tool_call_id": str(i), "content": "x" * 9000}]
msg = [{"role": "system", "content": "s" * 40000}, {"role": "user", "content": "vecchia"}, {"role": "user", "content": "fai questo"}, *passi]
piccoli, pochi = r._stretto(msg, pc.TOOLS_PC)
peso = len(json.dumps(piccoli)) + len(json.dumps(pochi))
ok(piccoli[1]["content"] == "fai questo" and piccoli[2]["role"] == "assistant" and peso < 24000, f"richiesta piccola e coerente ({peso // 4} token circa)")


# il limite di un modello di scorta non spegne quello principale
async def finto(messages, model, tools):
    if model == "principale":
        raise r.AIRouterError("occupato", puo_cambiare_modello=True)
    raise r.AIRouterError("finito", puo_cambiare_servizio=True)


r._chiama_modello = finto
try:
    asyncio.run(r._chiama_openrouter([], "principale", None))
except r.AIRouterError as e:
    ok(str(e) == "occupato" and not e.puo_cambiare_servizio, "il servizio principale non viene messo in pausa")
