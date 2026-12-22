"""Agganci nel cervello di Jack (app/ai_router.py, app/quotidiano.py, app/provider_claude.py):
- registro dei permessi: un file scritto da Jack e poi avviato con un comando non parte da solo in Auto;
  pc_comando parte dalla cartella utente (del /s /q * vietato anche in Ignora); comandi lunghissimi rifiutati;
- promemoria e chiamate nel fuso dell'utente;
- «Sempre» di un connettore vale per una sola azione (e si puo' ancora salvare);
- risposta tagliata per lunghezza (strada principale e riserve) con la riga che lo dice;
- argomenti non leggibili: lo strumento non parte;
- la spesa del mese non si legge sul ciclo principale.
Nessuna chiamata vera: tutto finto."""
import asyncio, json, os, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="")
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from app import ai_router, collegamento_pc, config, permessi_code, promemoria, provider_ai, provider_claude, quotidiano
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# --- 1. Registro dei permessi agganciato a _esegui_pc e _esegui_sistema.
consensi, mandati = [], []


async def consenso_finto(utente, chiave, avvisa, dettagli):
    consensi.append((chiave, dettagli))
    return False  # l'utente dice no: cosi' si vede che e' stato chiesto


async def chiedi_finto(utente, pc, azione, dati, attesa=None):
    mandati.append((azione, dati))
    return {"ok": True, "percorso": dati.get("percorso") or "", "nuovo": True, "righe": 1, "testo": "fatto"}


collegamento_pc.chiedi_consenso = consenso_finto
collegamento_pc.chiedi = chiedi_finto
ai_router._EVENTI.set(lambda t, d: None)
luogo = {"pc": "pc1", "pc_nome": "PC", "cartella": "C:/progetto"}


async def flusso_pc():
    stato = {"luogo_pc": luogo, "username": "mario", "conv_id": "chat-reg", "modo": "auto"}
    fuori = {}
    fuori["prima"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": "python a.py"})
    fuori["scrivi"] = await ai_router._esegui_pc(stato, "scrivi_file", {"percorso": "a.py", "contenuto": "print(1)"})
    fuori["dopo"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": "python a.py"})
    fuori["altra_chat"] = await ai_router._esegui_pc({**stato, "conv_id": "chat-altra"}, "esegui_comando",
                                                      {"comando": "python a.py"})
    fuori["lungo"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": "echo " + "x" * 9000})
    return fuori


fuori = asyncio.run(flusso_pc())
ver("NON" not in fuori["prima"], "Auto: «python a.py» senza file scritti da Jack parte da solo", fuori["prima"])
ver(fuori["scrivi"].startswith("Creato"), "Auto: scrivi_file parte", fuori["scrivi"])
ver("NON ha dato il permesso" in fuori["dopo"] and consensi and consensi[-1][1].get("comando") == "python a.py",
    "Auto: dopo aver scritto a.py, «python a.py» chiede il permesso", fuori["dopo"], consensi)
ver("NON" not in fuori["altra_chat"], "il registro vale solo per la sua chat", fuori["altra_chat"])
ver("troppo lungo" in fuori["lungo"] and not any(a == "comando" and len(d.get("comando", "")) > 8000 for a, d in mandati),
    "un comando oltre 8000 caratteri si rifiuta prima di classificarlo", fuori["lungo"])

ai_router._pc_scelto = lambda stato, pc: {"id": "pc1", "nome": "PC"}
mandati.clear()


async def flusso_sistema():
    stato = {"username": "mario", "conv_id": "chat-sis", "modo": "ignora", "pc_utente": [{"id": "pc1", "acceso": True}]}
    return await ai_router._esegui_sistema(stato, "pc_comando", {"comando": "del /s /q *"})


esito = asyncio.run(flusso_sistema())
ver("BLOCCATO" in esito and not any(a == "comando_pc" for a, _ in mandati),
    "pc_comando «del /s /q *» dalla cartella utente: vietato anche in Ignora", esito)

# --- 2. Promemoria e chiamate nel fuso dell'utente.
promemoria._FUSI_UTENTI["newyorkese"] = (10 ** 12, ZoneInfo("America/New_York"))
promemoria._FUSO_VALE = 10 ** 13
domani = (datetime.now(ZoneInfo("America/New_York")) + timedelta(days=2)).replace(hour=9, minute=0, second=0, microsecond=0)
quando = domani.strftime("%Y-%m-%dT%H:%M")
p = quotidiano.chiamami("newyorkese", "sveglia", quando)
ver(datetime.fromisoformat(p["quando"]).astimezone(ZoneInfo("America/New_York")).hour == 9,
    "chiamami: le 9 dette dall'utente sono le 9 di New York", p["quando"])
ver("New York" in quotidiano.esegui("chiamami", {"testo": "altra", "quando": quando}, "newyorkese", []),
    "chiamami: l'ora detta all'utente e' la sua")
speciale = quotidiano.promemoria_speciale({**p, "username": "newyorkese"})
ver(speciale["extra"].get("codice") == str(p["id"]), "l'avviso della chiamata porta il codice del promemoria", speciale)
ver(quotidiano.testo_chiamata("newyorkese", str(p["id"])) == "sveglia", "dal codice il testo, per chi l'ha chiesta")
ver(quotidiano.testo_chiamata("altro", str(p["id"])) is None, "dal codice niente testo per gli altri")
ver("notifica-chiamata" in json.dumps(quotidiano.STRUMENTI, ensure_ascii=False), "chiamami dice la verita': una notifica-chiamata")
desc = next(t for t in ai_router.TOOLS if t["function"]["name"] == "crea_promemoria")["function"]["description"]
ver("ora dell'utente" in desc and "SENZA" in desc, "crea_promemoria: l'ora e' quella dell'utente, senza fuso")


async def crea_promemoria():
    stato = {"messages": [], "username": "newyorkese", "prefs": {}, "user_message": "", "passi": [],
             "nomi_attivi": {"crea_promemoria"}}
    await ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_promemoria", "arguments": json.dumps(
        {"testo": "dentista", "quando": quando})}})
    return stato["messages"][-1]["content"]


testo = asyncio.run(crea_promemoria())
creato = [x for x in promemoria.elenca("newyorkese") if x["testo"] == "dentista"]
ver(creato and datetime.fromisoformat(creato[0]["quando"]).astimezone(ZoneInfo("America/New_York")).hour == 9
    and "New York" in testo, "crea_promemoria: letto e detto nel fuso dell'utente", testo)



async def ora_di(prefs, argomenti):
    stato = {"messages": [], "username": "x", "prefs": prefs, "user_message": "", "passi": [], "nomi_attivi": {"data_ora"}}
    await ai_router._esegui_chiamata(stato, {"id": "d1", "function": {"name": "data_ora", "arguments": json.dumps(argomenti)}})
    return stato["messages"][-1]["content"]

ver("America/New_York" in asyncio.run(ora_di({"paese": "US", "fuso": "America/New_York"}, {})),
    "data_ora senza fuso: l'ora del posto in cui vive l'utente (la stessa dei promemoria)")
ver("Europe/Rome" in asyncio.run(ora_di({}, {})) and "Asia/Tokyo" in asyncio.run(ora_di({"paese": "US"}, {"fuso": "Asia/Tokyo"})),
    "data_ora: in Italia l'ora italiana; un fuso chiesto vale sempre")

# --- 3. Il «Sempre» di un connettore vale per una sola azione, e si salva ancora.
chiavi = []


async def consenso_chiave(utente, chiave, avvisa, dettagli):
    chiavi.append(chiave)
    return True

collegamento_pc.chiedi_consenso = consenso_chiave


async def due_azioni():
    stato = {"username": "mario", "conv_id": "chat-con"}
    await ai_router._consenso_connettore(stato, {"dove": "Il mio servizio", "azione": "usare «leggi»"}, True)
    await ai_router._consenso_connettore(stato, {"dove": "Il mio servizio", "azione": "usare «scrivi»"}, True)

asyncio.run(due_azioni())
ver(len(set(chiavi)) == 2, "due strumenti dello stesso servizio: due «Sempre» diversi", chiavi)
ver(all(collegamento_pc._SEMPRE_DA_SALVARE.fullmatch(c) for c in chiavi), "le chiavi si possono ancora salvare", chiavi)
crea_file = next(t for t in ai_router.TOOLS if t["function"]["name"] == "crea_file")["function"]["description"]
ver("russo" in crea_file and "word" in crea_file, "crea_file: per russo, greco... si sceglie word")
team = " ".join(ai_router.NOVITA_E_LIMITI.split())
ver("A un Tavolo siedono al massimo 8 persone" in team and "3 allo stesso indirizzo in 7 giorni" in team
    and "non cambia l'IBAN" in team, "Jack sa le regole nuove del Team (Tavoli, pagamento, inviti)")

# --- 4. Argomenti non leggibili: lo strumento non parte.
partiti = []


async def rotti():
    stato = {"messages": [], "username": "mario", "prefs": {}, "user_message": "", "passi": [], "nomi_attivi": {"calcola"}}
    await ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "calcola", "arguments": '{"espressione": "2+'}})
    await ai_router._esegui_chiamata(stato, {"id": "c2", "function": {"name": "calcola", "arguments": {"espressione": "2+2"}}})
    return stato["messages"]

msgs = asyncio.run(rotti())
ver(msgs[0]["content"] == ai_router.ARGOMENTI_NON_LEGGIBILI, "JSON a meta': non si esegue, si chiede di richiamarlo", msgs[0])
ver("4" in msgs[1]["content"], "argomenti gia' letti (dizionario): si esegue", msgs[1])

# --- 5. Strada principale: la risposta tagliata per lunghezza lo dice.


class RispostaFinta:
    status_code = 200

    def __init__(self, righe):
        self._righe = righe

    async def aiter_lines(self):
        for r in self._righe:
            yield r

    async def aread(self):
        return b""


class FlussoFinto:
    def __init__(self, righe):
        self.righe = righe

    async def __aenter__(self):
        return RispostaFinta(self.righe)

    async def __aexit__(self, *a):
        return False


class ClientFinto:
    righe: list = []

    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def stream(self, *a, **k):
        return FlussoFinto(ClientFinto.righe)


def riga(d):
    return "data: " + json.dumps(d)


ai_router.httpx.AsyncClient = ClientFinto
ClientFinto.righe = [riga({"choices": [{"delta": {"content": "Prima parte"}}]}),
                     riga({"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "t1", "function": {"name": "crea_file", "arguments": '{"tit'}}]},
                                        "finish_reason": "length"}]}), "data: [DONE]"]
r = asyncio.run(ai_router._chiama_openrouter_stream({"model": "m"}, {}))
m = r["choices"][0]["message"]
ver(r.get("tagliata") and "tool_calls" not in m and m["content"].endswith(provider_ai.AVVISO_PASSO_TAGLIATO),
    "stream tagliato dentro uno strumento: lo strumento non parte, la riga lo dice", r)
ClientFinto.righe = [riga({"choices": [{"delta": {"content": "Testo lungo"}, "finish_reason": "length"}]}), "data: [DONE]"]


async def di_servizio():
    ai_router._DI_SERVIZIO.set(True)
    return await ai_router._chiama_openrouter_stream({"model": "m"}, {})

r = asyncio.run(di_servizio())
ver(r["choices"][0]["message"]["content"] == "Testo lungo", "chiamata di servizio: testo nudo, senza la riga")
ClientFinto.righe = [riga({"choices": [{"delta": {"content": "Tutto"}, "finish_reason": "stop"}]}), "data: [DONE]"]
r = asyncio.run(ai_router._chiama_openrouter_stream({"model": "m"}, {}))
ver(not r.get("tagliata") and r["choices"][0]["message"]["content"] == "Tutto", "risposta intera: niente riga")


async def parere():
    stato = {"profonda": True, "messages": [], "model": "x", "passi": []}
    return await ai_router._secondo_parere(stato, provider_ai.con_avviso_tagliata("a meta'"))

ver(asyncio.run(parere()).endswith(provider_ai.AVVISO_TAGLIATA), "risposta tagliata: niente secondo parere")


# --- 5b. Riserve gratuite: anche li' la risposta tagliata per lunghezza lo dice (ma non nelle chiamate di servizio).
class RiservaFinta:
    id = "groq"


async def chiama_finta(provider, messages, scelto, con_strumenti, timeout=40):
    return {"choices": [{"message": {"role": "assistant", "content": "Testo a meta'"}}], "tagliata": True}


async def modelli_finti(provider):
    return ["m1"]

ai_router._servizi_di_riserva = lambda: [RiservaFinta()]
ai_router._RISERVE_A_PEZZI = ()  # qui si prova la risposta intera della riserva (quella a pezzi: test_quote_ai)
ai_router._modelli_per = lambda pid, modelli, categoria, quanti=2: ["m1"]
provider_ai.modelli_disponibili = modelli_finti
provider_ai.chiama = chiama_finta
r = asyncio.run(ai_router._chiama_con_riserve([{"role": "user", "content": "ciao"}], ai_router.MODELLO_GENERICO, None))
ver(r["choices"][0]["message"]["content"].endswith(provider_ai.AVVISO_TAGLIATA), "riserve: risposta tagliata con la riga", r)


async def riserva_di_servizio():
    ai_router._DI_SERVIZIO.set(True)
    return await ai_router._chiama_con_riserve([{"role": "user", "content": "ciao"}], ai_router.MODELLO_GENERICO, None)

r = asyncio.run(riserva_di_servizio())
ver(r["choices"][0]["message"]["content"] == "Testo a meta'", "riserve, chiamata di servizio: testo nudo", r)

# --- 6. La spesa del mese non si legge sul ciclo principale.
letture = []
provider_claude._leggi_spesa_vera = provider_claude._leggi_spesa
provider_claude._leggi_spesa = lambda: letture.append(threading.current_thread() is threading.main_thread())
provider_claude._letta[0] = float("-inf")


async def sul_ciclo():
    provider_claude.spesa()
    for _ in range(100):  # il thread puo' partire tardi su un PC carico
        if letture:
            break
        await asyncio.sleep(0.05)

# Una macchina accesa da pochi secondi (i PC di GitHub): «mai letta» non deve sembrare «letta adesso».
orologio, time.monotonic = time.monotonic, lambda: 5.0
try:
    provider_claude.spesa()
    ver(letture == [True], "macchina appena accesa: la spesa si legge lo stesso", letture)
finally:
    time.monotonic = orologio
letture.clear()
provider_claude._letta[0] = float("-inf")
asyncio.run(sul_ciclo())
ver(letture == [False], "sul ciclo principale la spesa si rilegge in un thread a parte", letture)
provider_claude._letta[0] = float("-inf")
provider_claude.spesa()
ver(letture[-1] is True, "fuori dal ciclo si legge subito", letture)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
