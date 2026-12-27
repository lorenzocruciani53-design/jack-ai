"""Jack cancella davvero le chat quando glielo chiedi, e non promette a vuoto (21/12: «cancelli tutte le chat su Jack
Code?» -> «Lo faccio subito.» e niente, perche' non aveva nessuno strumento per farlo).

Database in memoria, modello finto, pulsante di conferma finto: niente AI, niente Supabase, niente PC veri."""
import os
import pathlib
import sys

os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="",
                  ANTHROPIC_API_KEY="", JACK_SENZA_CORNICE="1")
os.environ.setdefault("SECRET_KEY", "t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import asyncio  # noqa: E402
import json  # noqa: E402

from app import ai_router, campi, collegamento_pc, config, elimina_chat, storage, web_comune  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else extra)
    ok &= bool(condizione)


U = "prova_elimina"


def prepara() -> dict:
    """Un account con 3 sessioni di Jack Code (una bloccata col PIN), la sessione in cui si parla, 2 chat normali e
    una chat in un progetto normale."""
    for c in storage.elenca_conversazioni(U):
        storage.elimina_conversazione(U, c["id"])
    codice = storage.crea_progetto(U, "sessione", "", "codice")
    normale = storage.crea_progetto(U, "Viaggi", "", "chat")
    ids = {}
    for nome, progetto in (("vespa", codice), ("paint", codice), ("pin", codice), ("questa", codice),
                           ("ricetta", None), ("vespa normale", None), ("viaggio", normale)):
        c = storage.crea_conversazione(U, progetto["id"] if progetto else None)
        storage.rinomina_conversazione(U, c["id"], f"Chat {nome}")
        storage.salva_messaggio(c["id"], "user", f"ciao da {nome}")
        ids[nome] = c["id"]
    storage.aggiorna_conversazione(U, ids["pin"], {"locked": True})
    return ids


def rimaste() -> set[str]:
    return {c["title"] for c in storage.elenca_conversazioni(U)}


# ---------------------------------------------------------------- quali chat sceglie
ids = prepara()
s = elimina_chat.scegli(U, "jack_code", "", ids["questa"])
chk("Jack Code: solo le sessioni di Code, senza questa e senza quella col PIN",
    {c["title"] for c in s["chat"]} == {"Chat vespa", "Chat paint"} and s["questa"] and s["pin"] == 1, s)
s = elimina_chat.scegli(U, "chat", "", ids["questa"])
chk("chat normali: anche quella nel progetto Viaggi, nessuna di Code",
    {c["title"] for c in s["chat"]} == {"Chat ricetta", "Chat vespa normale", "Chat viaggio"} and not s["questa"], s)
s = elimina_chat.scegli(U, "tutte", "vespa", ids["questa"])
chk("con una parola: solo le chat col titolo che la contiene",
    {c["title"] for c in s["chat"]} == {"Chat vespa", "Chat vespa normale"}, s)
web_comune._IN_CORSO.setdefault(U, {})[ids["paint"]] = 1.0
s = elimina_chat.scegli(U, "jack_code", "", ids["questa"])
chk("una chat dove Jack sta ancora rispondendo resta", [c["title"] for c in s["chat"]] == ["Chat vespa"]
    and s["in_corso"] == 1, s)
web_comune._IN_CORSO.pop(U, None)


# ---------------------------------------------------------------- lo strumento, col pulsante finto
def strumento(argomenti: dict, scelta: bool, conv: str) -> tuple[str, list, list]:
    schede, eventi = [], []

    async def consenso_finto(utente, chiave, avvisa, dettagli):
        schede.append((chiave, dettagli))
        return scelta

    vero = collegamento_pc.chiedi_consenso
    collegamento_pc.chiedi_consenso = consenso_finto
    segno = ai_router._EVENTI.set(lambda tipo, dato: eventi.append((tipo, dato)))
    try:
        esito = asyncio.run(ai_router._elimina_le_chat({"username": U, "conv_id": conv}, argomenti))
    finally:
        ai_router._EVENTI.reset(segno)
        collegamento_pc.chiedi_consenso = vero
    return esito, schede, eventi


ids = prepara()
prima = rimaste()
esito, schede, eventi = strumento({"quali": "jack_code"}, False, ids["questa"])
chk("l'utente preme «No»: non si elimina niente", rimaste() == prima and "NON ha premuto" in esito, esito)
chiave, d = schede[0]
chk("la scheda dice quante e quali, in rosso e senza «Sempre in questa chat»",
    d["tipo"] == "elimina" and d["rischio"] == "pericoloso" and d["quante"] == 2
    and set(d["titoli"]) == {"Chat vespa", "Chat paint"} and "#pericoloso" in chiave, (chiave, d))

fermate, vero_eliminate = [], collegamento_pc.eliminate


async def eliminate_finto(utente, sessioni):
    fermate.extend(sessioni)


collegamento_pc.eliminate = eliminate_finto
collegamento_pc.imposta_luogo(U, storage.ottieni_conversazione(U, ids["vespa"])["project_id"], "pc1", "C:\\vespa")
esito, schede, eventi = strumento({"quali": "jack_code"}, True, ids["questa"])
collegamento_pc.eliminate = vero_eliminate
chk("l'utente preme «Elimina»: le sessioni di Code spariscono davvero",
    rimaste() == prima - {"Chat vespa", "Chat paint"}, rimaste())
chk("e si fermano i programmi rimasti accesi li'", sorted(fermate) == sorted((ids[x], "pc1", "C:\\vespa") for x in ("vespa", "paint")), fermate)
chk("restano la chat in cui si parla, quella col PIN e tutte le chat normali",
    {"Chat questa", "Chat pin", "Chat ricetta", "Chat vespa normale", "Chat viaggio"} <= rimaste(), rimaste())
chk("Jack sa cosa e' successo davvero (e cosa e' rimasto)",
    "Eliminate davvero 2 sessioni di Jack Code" in esito and "PIN" in esito and "questa chat" in esito, esito)
chk("la pagina ricarica l'elenco delle chat", ("chat-eliminate", "2") in eventi, eventi)

esito, schede, _ = strumento({"quali": "jack_code"}, True, ids["questa"])
chk("niente da eliminare: nessuna scheda e lo dice", not schede and "non e' stato eliminato niente" in esito, esito)
esito, _, _ = strumento({"quali": "boh"}, True, ids["questa"])
chk("un «quali» sbagliato non elimina niente", esito.startswith("Errore"), esito)

# A voce o in un lavoro in sottofondo il pulsante non c'e': non si elimina niente.
esito = asyncio.run(ai_router._elimina_le_chat({"username": U, "conv_id": ids["questa"], "vocale": True},
                                              {"quali": "tutte"}))
chk("a voce non elimina (serve il pulsante nella chat scritta)", esito.startswith("Non fatto"), esito)

# ---------------------------------------------------------------- le promesse senza strumenti, senza PC
SENZA_PC = {"pc_utente": [], "nomi_attivi": {"elimina_chat", "ricerca_web"}}
for frase in ("Lo faccio subito.", "Certo, me ne occupo io.", "Fatto!", "Ok, procedo.",
              "Sto cancellando le chat di Jack Code."):
    chk(f"promessa a vuoto senza PC fermata: «{frase}»",
        ai_router._solo_a_parole(dict(SENZA_PC), frase).startswith("(Controllo automatico"))
chk("la nota dice anche cosa fare se nessuno strumento puo' farlo",
    "non promettere" in ai_router._solo_a_parole(dict(SENZA_PC), "Lo faccio subito."))
chk("e non parla del PC (non c'e')", "pc_" not in ai_router._solo_a_parole(dict(SENZA_PC), "Lo faccio subito."))
chk("in Pianificazione (Jack Code) il piano non e' una promessa a vuoto",
    ai_router._solo_a_parole({**SENZA_PC, "modo": "piano"}, "Apro Paint e procedo col disegno.") == "")
chk("«se approvi, procedo» e' un'offerta", ai_router._solo_a_parole(dict(SENZA_PC), "Se approvi, procedo.") == "")
POESIA = ("Ora te la scrivo:\n\nNel silenzio del mattino\nla Vespa bianca sul cammino,\n" * 4) + "Ti piace?"
for frase in ("Ciao! Come posso aiutarti?", "Se vuoi lo faccio subito.", "Posso cancellarle io: vuoi?",
              "Sto bene, grazie! Tu?", "Procedo?", "Questo non me ne occupo io, lo fa la banca.", POESIA):
    chk(f"risposta normale lasciata stare: «{frase[:40]}…»", ai_router._solo_a_parole(dict(SENZA_PC), frase) == "")


# ---------------------------------------------------------------- la risposta intera, col modello finto
def risposta(chiesto: str, risposte: list, luogo_pc=None, storia=()) -> tuple[dict, list, list]:
    giri, eventi, coda = [], [], list(risposte)

    async def modello_finto(messages, model, tools=None, **k):
        giri.append(str(messages[-1]["content"]))
        prossima = coda.pop(0) if coda else "Ecco."
        if isinstance(prossima, dict):  # una chiamata a uno strumento
            nomi = {t["function"]["name"] for t in tools or []}
            assert prossima["name"] in nomi, f"{prossima['name']} non e' tra gli strumenti"
            return {"choices": [{"message": {"content": None, "tool_calls": [
                {"id": "c1", "type": "function",
                 "function": {"name": prossima["name"], "arguments": json.dumps(prossima["argomenti"])}}]}}]}
        return {"choices": [{"message": {"content": prossima}}]}

    async def prompt_pc_finto(u, luogo, chi=None):
        return ""

    async def consenso_finto(utente, chiave, avvisa, dettagli):
        eventi.append(("scheda", dettagli.get("quante")))
        return True

    veri = (ai_router._chiama_con_riserve, ai_router._pc_dell_utente, ai_router._prompt_pc,
            collegamento_pc.chiedi_consenso)
    ai_router._chiama_con_riserve = modello_finto
    ai_router._pc_dell_utente = lambda u: [{"id": "pc1", "nome": "PC1", "acceso": True}] if luogo_pc else []
    ai_router._prompt_pc = prompt_pc_finto
    collegamento_pc.chiedi_consenso = consenso_finto
    segno = ai_router._EVENTI.set(lambda tipo, dato: eventi.append((tipo, dato)))
    try:
        esito = asyncio.run(ai_router.chat_completion(
            list(storia), chiesto, username=U, conv_id_corrente=ids["questa"], luogo_pc=luogo_pc,
            modo_code="auto" if luogo_pc else None))
    finally:
        ai_router._EVENTI.reset(segno)
        (ai_router._chiama_con_riserve, ai_router._pc_dell_utente, ai_router._prompt_pc,
         collegamento_pc.chiedi_consenso) = veri
    return esito, giri, eventi


LUOGO = {"pc": "pc1", "cartella": "", "pc_nome": "PC1", "tipo": "sessione"}

# Il caso vero: sessione di Code su PC1 acceso, e Jack promette tre volte.
ids = prepara()
esito, giri, eventi = risposta("cancelli tutte le chat su jack code?",
                               ["Lo faccio subito.", "Lo faccio subito.", "Lo faccio subito."], LUOGO)
chk("promette tre volte: la promessa non resta come risposta", esito["reply"] == ai_router._NON_FATTO, esito)
chk("e la promessa sparisce dallo schermo", [t for t, _ in eventi].count("reset") >= 3, eventi)
chk("nessuna chat eliminata senza il pulsante", len(rimaste()) == 7, rimaste())

# Lo stesso, ma Jack usa lo strumento: compare la scheda, le chat spariscono davvero.
ids = prepara()
esito, giri, eventi = risposta("cancelli tutte le chat su jack code?",
                               [{"name": "elimina_chat", "argomenti": {"quali": "jack_code"}},
                                "Fatto: ho eliminato 2 sessioni di Jack Code. Restano questa e quella col PIN."], LUOGO)
chk("in Code su PC1: scheda con 2 sessioni, poi eliminate davvero",
    ("scheda", 2) in eventi and rimaste() == {"Chat questa", "Chat pin", "Chat ricetta", "Chat vespa normale",
                                              "Chat viaggio"}, (eventi, rimaste()))
chk("dopo lo strumento «Fatto» e' vero: nessuna spinta", esito["reply"].startswith("Fatto: ho eliminato"), esito)

# In una chat normale, senza PC: prima promette, poi (spinto) usa lo strumento.
ids = prepara()
esito, giri, eventi = risposta("cancella le chat normali",
                               ["Lo faccio subito.", {"name": "elimina_chat", "argomenti": {"quali": "chat"}},
                                "Eliminate 3 chat normali."])
chk("chat normale: «Lo faccio subito.» viene rimandato e poi lo fa davvero",
    len(giri) == 3 and giri[1].startswith("(Controllo automatico") and ("scheda", 3) in eventi
    and "Chat ricetta" not in rimaste(), (giri, eventi))

esito, giri, eventi = risposta("ciao jack", ["Ciao! Come posso aiutarti?"])
chk("un saluto senza PC: una sola chiamata, nessuna spinta", len(giri) == 1 and ("reset", "") not in eventi,
    (giri, eventi))

# ---------------------------------------------------------------- «chiudi» archivia, e «sì» risponde a Jack (22/12)
for frase, atteso in (("chiudi tutte le chat di code", "archivia"), ("archivia le chat vecchie", "archivia"),
                      ("puoi chiudere le sessioni di jack code?", "archivia"), ("cancella tutte le chat di Jack Code", "elimina"),
                      ("chiudi whatsapp", ""), ("chiudi le chat di whatsapp", ""), ("chiudi questa chat", ""),
                      ("come si chiudono le chat?", ""), ("come faccio a chiudere le chat?", ""),
                      ("non chiudere le chat", ""), ("chiudi la finestra", ""), ("ciao", "")):
    chk(f"«{frase}» -> {atteso or 'niente'}", elimina_chat.cosa_vuole(frase) == atteso, elimina_chat.cosa_vuole(frase))

VUOI = ("Ok, elimino le sessioni di Jack Code.\n\nQuesta azione eliminerà tutte le tue sessioni di Jack Code. Le chat "
        "normali non vengono toccate.\n\nVuoi procedere?")
for detto, di_jack, atteso in (
        ("si", VUOI, "si"), ("Sì!", VUOI, "si"), ("ok", VUOI, "si"), ("sì grazie", VUOI, "si"), ("yes", VUOI, "si"),
        ("vai pure", VUOI, "si"), ("no", VUOI, "no"), ("no grazie", VUOI, "no"),
        ("si", VUOI + "\n\n```suggerimenti\nSì\nNo\n```", "si"), ("sì", "Se vuoi ti creo un promemoria.", "si"),
        ("ok", "Se vuoi ti creo un promemoria.", ""), ("ok grazie", "Ti serve altro?", ""), ("ciao", VUOI, ""),
        ("si", "Roma è la capitale d'Italia.", ""), ("si", "", ""), ("si ma solo quelle vecchie di un mese", VUOI, "")):
    esito = campi.risponde_a_jack(detto, di_jack)
    chk(f"«{detto}» dopo «{di_jack[-25:]!r}» -> {atteso or 'niente'}", esito == atteso, esito)

STORIA = [{"role": "user", "content": "chiudi tutte le chat di code"}, {"role": "assistant", "content": VUOI}]
campo, sicuro = asyncio.run(ai_router._capisci_campo("si", STORIA, False, None))
chk("«si» dopo «Vuoi procedere?» non e' una chiacchiera", campo == campi.AZIONE and sicuro < 2, (campo, sicuro))
campo, _ = asyncio.run(ai_router._capisci_campo("si", [], False, None))
chk("«si» senza una domanda prima resta una chiacchiera", campo == campi.CHIACCHIERA, campo)

ids = prepara()
prima = rimaste()
esito, giri, eventi = risposta("chiudi tutte le chat di code", [{"name": "archivia_chat", "argomenti": {"quali": "jack_code"}},
                                                               "Ho archiviato 2 sessioni di Jack Code."])
archiviate = {c["title"] for c in storage.elenca_conversazioni(U) if c.get("archived")}
chk("«chiudi»: archiviate le 2 sessioni, niente eliminato e nessuna scheda", archiviate == {"Chat vespa", "Chat paint"}
    and rimaste() == prima and not [e for e in eventi if e[0] == "scheda"], (archiviate, eventi))
chk("Jack sa che «chiudere» e' archiviare", "archivia_chat" in giri[0], giri[0][-300:])
esito, giri, eventi = risposta("chiudi tutte le chat di code", [{"name": "archivia_chat", "argomenti": {"quali": "jack_code"}},
                                                               "Erano gia' chiuse."])
chk("gia' archiviate: lo dice", "Nessuna da archiviare" in giri[1], giri)

ids = prepara()
esito, giri, eventi = risposta("si", [{"name": "elimina_chat", "argomenti": {"quali": "jack_code"}}, "Eliminate 2 sessioni."],
                               storia=STORIA)
chk("al «si» arriva la domanda a cui risponde, senza la forma da chiacchiera",
    "Vuoi procedere?" in giri[0] and "non e' un saluto" in giri[0] and "messaggio tra amici" not in giri[0], giri[0])
chk("e il pulsante rosso resta: niente si elimina a parole", ("scheda", 2) in eventi, eventi)

# ---------------------------------------------------------------- le AI cadono dopo l'azione: si dice cosa e' fatto (22/12)
def cade(chiesto: str, passi: list, errore: Exception, **k):
    """Il modello finto fa i passi, poi tutte le AI smettono di rispondere. Ritorna (esito o None, eventi, errore o None)."""
    eventi, coda = [], list(passi)

    async def modello_finto(messages, model, tools=None, **_):
        if not coda:
            raise errore
        p = coda.pop(0)
        return {"choices": [{"message": {"content": None, "tool_calls": [
            {"id": f"c{len(coda)}", "type": "function", "function": {"name": p[0], "arguments": json.dumps(p[1])}}]}}]}

    async def consenso_finto(utente, chiave, avvisa, dettagli):
        return False

    veri = ai_router._chiama_con_riserve, collegamento_pc.chiedi_consenso
    ai_router._chiama_con_riserve, collegamento_pc.chiedi_consenso = modello_finto, consenso_finto
    segno = ai_router._EVENTI.set(lambda tipo, dato="": eventi.append((tipo, dato)))
    try:
        return asyncio.run(ai_router.chat_completion([], chiesto, username=U, conv_id_corrente=ids["questa"], **k)), eventi, None
    except Exception as exc:  # noqa: BLE001
        return None, eventi, exc
    finally:
        ai_router._EVENTI.reset(segno)
        ai_router._chiama_con_riserve, collegamento_pc.chiedi_consenso = veri


ARCHIVIA = ("archivia_chat", {"quali": "jack_code"})
OCCUPATE = ai_router.AIRouterError("Nessun servizio AI risponde in questo momento: riprova tra poco.")
for nome, errore in (("AI occupate", OCCUPATE), ("tempo scaduto", ai_router.TempoScaduto()), ("errore nostro", KeyError("x"))):
    ids = prepara()
    esito, eventi, exc = cade("chiudi tutte le chat di code", [ARCHIVIA], errore)
    detto = (esito or {}).get("reply", "")
    chk(f"{nome} dopo aver archiviato: dice cosa ha fatto, niente errore",
        "Archiviate 2" in detto and "non va rifatto" in detto and esito["ricevute"] and esito["azioni"] == ["archivia_chat"], (esito, exc))
    chk(f"{nome}: sullo schermo arriva lo stesso testo", ("testo", detto) in eventi, eventi)
ids = prepara()
esito, _, exc = cade("chiudi tutte le chat di code", [], OCCUPATE)
chk("le AI non rispondono e non e' stato fatto niente: resta l'errore", esito is None and exc is OCCUPATE, (esito, exc))
esito, _, exc = cade("elimina tutte le chat di code", [("elimina_chat", {"quali": "jack_code"})], OCCUPATE)
chk("pulsante «No» e poi le AI cadono: niente «fatto», resta l'errore", esito is None and exc is OCCUPATE, (esito, exc))

R1, R2 = {"testo": "Mail mandata a Giulia", "visto": True}, {"testo": "Promemoria salvato: «latte»", "visto": True}
DUBBIA = {"testo": "Messaggio mandato a Marco" + ai_router._NON_VISTO, "visto": False}
testo = ai_router._fatto_ma_interrotto({"ricevute": [R1, R2, DUBBIA]})
chk("piu' azioni: un elenco, e quella non vista sta a parte", testo.startswith("- Mail mandata a Giulia\n- Promemoria")
    and "Da controllare: Messaggio mandato a Marco" in testo and "controlla, così non parte due volte" in testo
    and "non va rifatto" not in testo, testo)
testo = ai_router._fatto_ma_interrotto({"mandato_davvero": True})
chk("fatto qualcosa ma senza ricevuta: lo dice, senza inventare cosa", testo.startswith("Ho già fatto una parte"), testo)
testo = ai_router._fatto_ma_interrotto({"ricevute": [R1, R2], "vocale": True})
chk("a voce: frasi, niente elenco", "\n" not in testo and "- " not in testo and "Giulia. Promemoria" in testo, testo)
chk("solo letture: niente", ai_router._fatto_ma_interrotto({"ricevute": []}) == "")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
