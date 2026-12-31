"""Il Team e il modello a pagamento (31/12/2026): @Jack in chat, i riassunti e i Tavoli li paga la scorta, e l'ultimo pezzo della scorta resta al
modello veloce, cosi' un'azienda non finisce subito sui gratuiti."""
import os
os.environ.update(OPENROUTER_API_KEY="", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", SECRET_KEY="t", JACK_PERSONALE="", ANTHROPIC_API_KEY="finta", CLAUDE_TETTO_MESE="1000",
                  CLAUDE_TETTO_PROVE="", BREVO_API_KEY="", RESEND_API_KEY="")
import asyncio, pathlib, sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import ai_router, config, crediti, preferenze, provider_claude as pc, push, ragionamento, team, team_chat, team_pagamenti as tp, team_tavoli, users
import in_prova; in_prova.team_creati()  # noqa: E402,E702
assert not config.SUPABASE_URL
config.ANTHROPIC_API_KEY = "finta"
ok = True


def ver(c, m, extra=""):
    global ok
    ok &= bool(c)
    print("OK  " if c else "FAIL", m, "" if c else extra)


HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"
richieste, gratis, avvisi, GUASTO, TESTO = [], [], [], [False], ["Va bene: ordiniamo lunedì."]


async def flusso(anthropic, parametri, su_testo, veloce, piu_forte=False):
    if GUASTO[0]:
        raise pc.ClaudeNonDisponibile("giu'")
    richieste.append(parametri)
    return SimpleNamespace(usage=SimpleNamespace(input_tokens=2000, output_tokens=200, cache_read_input_tokens=0, cache_creation_input_tokens=0),
                           stop_reason="end_turn", content=[SimpleNamespace(type="text", text=TESTO[0])], model=parametri["model"])


async def gratuita(messaggi, riservata=False):
    gratis.append(riservata)
    return "Risposta dei gratuiti."


pc._flusso, ai_router.chiamata_di_servizio = flusso, gratuita
push.manda = lambda u, titolo, testo, **k: avvisi.append((u, testo))
fine = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
for u in ("capo", "luca", "mara", "pino"):
    users.registra(u, u + "@esempio.it", "password-123", confermata=True)
tid = team.crea("capo", "Verdolini", "azienda", "bar")["id"]


def dentro(x):
    for u in ("luca", "mara", "pino"):
        x["membri"][u] = {**x["membri"]["capo"], "ruolo": "dipendente"}
    x.update(abbonamento={"id": "s", "piano": "plus", "stato": "active", "persone": 5, "periodo": "mese", "fine": fine, "chi": "capo", "potenziati": 1},
             potenziati=["mara"], prova_fino="2000-01-01T00:00:00+00:00")


team.cambia(tid, dentro)
for u in ("luca", "mara", "pino"):
    preferenze.aggiorna_interni(u, lambda d: d.__setitem__("_team", tid))
T = lambda: team.leggi(tid)  # noqa: E731
usati = lambda: tp._leggi_monte(tid)["usati"]  # noqa: E731


def monte(**per_persona):
    m = tp._leggi_monte(tid)
    m.update(usati=per_persona.pop("usati", 0), extra=per_persona.pop("extra", 0), avviso=0, per_persona=per_persona)
    richieste.clear(), gratis.clear()


def modelli():
    return [r["model"] for r in richieste]


ver(tp.monte_settimana(T()) == 5000 and tp.limite_persona(T()) == 1250 and tp.potenziato("mara"), "il Team della prova")

# ---------------------------------------------------------------- @Jack nella chat del Team
cid = next(iter(team_chat._indice(tid)["conversazioni"]), None) or team_chat.elenco("capo")["conversazioni"][0]["id"]
team_chat.manda("luca", cid, "@Jack quando ordiniamo il caffè?")
monte()
prima = preferenze.interni("luca").get(crediti._CHIAVE)
r = asyncio.run(team_chat.risposta_di_jack("luca", cid))
ver(modelli() == [HAIKU] and not gratis and "lunedì" in str(r), "@Jack in chat: il modello veloce a pagamento", (modelli(), gratis, r))
ver(usati() > 0 and tp._leggi_monte(tid)["per_persona"].get("luca") == usati(), "lo paga la scorta, sulla parte di chi ha chiamato")
ver(preferenze.interni("luca").get(crediti._CHIAVE) == prima, "l'uso personale della settimana non si tocca")
ver(crediti.chi_scrive() is None, "dopo, il conto di chi scrive torna com'era")
monte()
asyncio.run(team_chat.risposta_di_jack("mara", cid))
ver(modelli() == [HAIKU] and usati() > 0, "anche per chi ha il posto potenziato: e' una cosa del Team")
monte(luca=1250, usati=1250)
r = asyncio.run(team_chat.risposta_di_jack("luca", cid))
ver(not richieste and gratis == [True] and "gratuiti" in str(r), "finita la sua parte: i gratuiti che non addestrano", (modelli(), gratis))
monte()
GUASTO[0] = True
r = asyncio.run(team_chat.risposta_di_jack("luca", cid))
ver(gratis == [True] and usati() == 0 and "gratuiti" in str(r), "servizio giu': risponde un gratuito e non si paga niente")
GUASTO[0] = False
config.ANTHROPIC_API_KEY, gratis[:] = "", []
asyncio.run(team_chat.risposta_di_jack("luca", cid))
ver(gratis == [True], "senza la chiave: come prima")
config.ANTHROPIC_API_KEY = "finta"

# ---------------------------------------------------------------- un Tavolo
monte()
TESTO[0] = '{"riassunto": "Si ordina lunedì.", "proposte": [{"titolo": "Lunedì", "pro": ["presto"], "contro": []}]}'
v = team_tavoli.apri("capo", "Quando ordinare il caffè", ["luca", "pino"], 1)
asyncio.run(team_tavoli.esegui_giri(tid, v["id"]))
v = team_tavoli.leggi("capo", v["id"])
ver(modelli() == [HAIKU] * 3 + [SONNET] and not gratis and v["stato"] == "sintesi" and v["sintesi"]["proposte"], "il Tavolo: parlano col veloce, conclude quello di mezzo", (modelli(), gratis, v["stato"]))
ver(list(tp._leggi_monte(tid)["per_persona"]) == ["capo"], "lo paga la parte di chi l'ha aperto")
TESTO[0] = "ecco"


# ---------------------------------------------------------------- l'ultimo pezzo della scorta
def chiedi(u, voto):
    async def giro():
        await crediti.inizia(u)
        x = ragionamento.Valutazione("ragionamento", voto, [], 4 if voto > 1 else 1)
        ai_router._PER_CHI_PAGA.set(ai_router._forza(x, x.profonda))
        ai_router._PENSIERO.set("medio")
        richieste.clear()
        if not crediti.claude_permesso():
            return "gratuiti"
        try:
            await ai_router._chiama_libero([{"role": "user", "content": "prova"}], ai_router.MODELLO_CLAUDE if x.profonda else ai_router.MODELLO_CLAUDE_VELOCE, None)
        except ai_router.AIRouterError:
            return "nessuno"
        return modelli()[-1]
    return asyncio.run(giro())


monte()
ver([chiedi("luca", n) for n in (1, 2, 3)] == [HAIKU, SONNET, OPUS], "scorta piena: il modello giusto per ogni domanda")
for nome, stato in (("la scorta del Team", {"usati": 4500}), ("la sua parte", {"usati": 1130, "luca": 1130}), ("quasi", {"usati": 4490})):
    monte(**stato)
    ver([chiedi("luca", n) for n in (1, 2, 3)] == [HAIKU] * 3, f"{nome} all'ultimo pezzo: risponde sempre il veloce, mai un gratuito")
monte(usati=4500, extra=2000)
ver(chiedi("luca", 3) == OPUS, "con l'uso comprato in piu' torna a pensare")
monte(usati=5000)
ver(chiedi("luca", 1) == "gratuiti" and chiedi("mara", 1) == SONNET, "finita tutta: i gratuiti, tranne il posto potenziato")
monte(usati=4400)
asyncio.run(crediti.inizia("luca"))


async def quanto_puo_scrivere():
    await crediti.inizia("luca")
    return crediti.liberi_per_pensare(), crediti.crediti_liberi(in_fondo=True)
ver(asyncio.run(quanto_puo_scrivere()) == (100, 600), "una risposta lunga non puo' mangiarsi il pezzo messo da parte")
monte(usati=4490)
avvisi.clear()
tp.addebita(tid, "luca", 20)
tp.addebita(tid, "luca", 600)
ver(len(avvisi) == 1 and avvisi[0][0] == "capo" and "modelli veloci" in avvisi[0][1], "chi paga lo sa quando si passa al veloce, una volta sola", avvisi)
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
