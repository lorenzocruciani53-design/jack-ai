"""Risposta tagliata per lunghezza: in fondo c'e' una riga che lo dice, e gli strumenti chiamati a meta' (con gli
argomenti incompleti) non partono. Modello a pagamento (provider_claude) e servizi di riserva (provider_ai).
Nessuna chiamata vera: risposte finte."""
import asyncio, json, os, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="")
from app import config, crediti, provider_ai, provider_claude
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


TAGLIATA, PASSO = provider_ai.AVVISO_TAGLIATA, provider_ai.AVVISO_PASSO_TAGLIATO

# --- 1. La riga in fondo.
ver(provider_ai.con_avviso_tagliata("Ecco la prima parte.  \n") == "Ecco la prima parte.\n\n" + TAGLIATA,
    "testo tagliato: il testo che c'e', una riga vuota e la riga che lo dice")
ver(provider_ai.con_avviso_tagliata("") == PASSO and provider_ai.con_avviso_tagliata(None) == PASSO,
    "niente testo: resta la riga (mai una risposta vuota)")
col_passo = provider_ai.con_avviso_tagliata("Ora salvo il file.", passo_tagliato=True)
ver(col_passo.startswith("Ora salvo il file.") and col_passo.endswith(PASSO), "strumento tagliato a meta': la riga dice che si e' fermato")
aperto = provider_ai.con_avviso_tagliata("Ecco il codice:\n```python\nprint(1")
ver(aperto.endswith("print(1\n```\n\n" + TAGLIATA) and aperto.count("```") % 2 == 0,
    "tagliata dentro un blocco di codice: il blocco si chiude, la riga resta fuori", aperto)
chiuso = provider_ai.con_avviso_tagliata("Ecco:\n```\nprint(1)\n```\ne poi")
ver(chiuso.count("```") == 2, "blocco di codice gia' chiuso: non se ne aggiunge un altro")
ver(provider_ai.con_avviso_tagliata(aperto) == aperto and provider_ai.con_avviso_tagliata(col_passo) == col_passo,
    "la riga non si mette mai due volte")
ver(all("«continua»" in a for a in (TAGLIATA, PASSO)), "la riga dice cosa fare: scrivere «continua»")
ver(not any(marca in (TAGLIATA + PASSO).lower() for marca in ("claude", "anthropic", "gpt", "openai", "gemini", "grok")),
    "nessun nome di AI nella riga che l'utente vede")


# --- 2. Gli strumenti chiamati a meta' si tolgono, quelli interi restano.
def chiamata(nome, argomenti, id_="c1"):
    return {"id": id_, "type": "function", "function": {"name": nome, "arguments": argomenti}}


m = {"role": "assistant", "content": None,
     "tool_calls": [chiamata("cerca_web", '{"domanda": "meteo Roma"}'), chiamata("crea_documento", '{"titolo": "Libro", "testo": "C\'era una vol', "c2")]}
ver(provider_ai.togli_chiamate_incomplete(m) and [c["function"]["name"] for c in m["tool_calls"]] == ["cerca_web"],
    "due strumenti, il secondo tagliato: resta solo quello intero")
m = {"role": "assistant", "content": "Salvo.", "tool_calls": [chiamata("crea_documento", '{"titolo": "Lib')]}
ver(provider_ai.togli_chiamate_incomplete(m) and "tool_calls" not in m and m["content"] == "Salvo.",
    "un solo strumento tagliato: non resta nessuna chiamata, il testo non si tocca")
m = {"role": "assistant", "content": None, "tool_calls": [chiamata("data_ora", "{}"), chiamata("cerca_web", {"domanda": "x"}, "c2")]}
ver(not provider_ai.togli_chiamate_incomplete(m) and len(m["tool_calls"]) == 2, "argomenti interi (anche gia' letti): non si tocca niente")
m = {"role": "assistant", "content": None, "tool_calls": [chiamata("data_ora", ""), chiamata("cerca_web", "", "c2")]}
ver(provider_ai.togli_chiamate_incomplete(m) and [c["id"] for c in m["tool_calls"]] == ["c1"],
    "argomenti vuoti: vanno bene, ma non nell'ultima chiamata (non erano ancora arrivati)")
ver(not provider_ai.togli_chiamate_incomplete({"role": "assistant", "content": "Ciao"}), "nessuno strumento: niente da togliere")

# --- 3. I servizi di riserva (formato OpenAI): finish_reason «length».
prossima: list = [None]
inviate: list = []


class RispostaFinta:
    def __init__(self, dati):
        self._dati = json.loads(json.dumps(dati))

    def raise_for_status(self):
        pass

    def json(self):
        return self._dati


class ClienteFinto:
    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, json=None, headers=None):
        inviate.append(json)
        return RispostaFinta(prossima[0])


provider_ai.httpx = types.SimpleNamespace(AsyncClient=ClienteFinto)  # mai la rete vera
FINTO = provider_ai.Provider(id="finto", nome="Finto", base_url="https://finto.invalid/v1", chiave=lambda: "k")


def riserva(messaggio, fine):
    prossima[0] = {"choices": [{"message": messaggio, "finish_reason": fine}], "usage": {"total_tokens": 9}}
    return asyncio.run(provider_ai.chiama(FINTO, [{"role": "user", "content": "ciao"}], "modello-finto", None))


d = riserva({"role": "assistant", "content": "Comincio a scrivere il documento",
             "tool_calls": [chiamata("crea_documento", '{"titolo": "Libro", "testo": "Capitolo 1. C')]}, "length")
ver(d.get("tagliata") is True and d.get("passo_tagliato") is True and "tool_calls" not in d["choices"][0]["message"],
    "riserva tagliata dentro uno strumento: lo strumento non parte e chi chiama lo sa", d)
ver(d["choices"][0]["message"]["content"] == "Comincio a scrivere il documento",
    "riserva: il testo resta nudo (di li' passano anche le chiamate di servizio), la riga la mette chi risponde all'utente")
d = riserva({"role": "assistant", "content": "Un testo lungo che si ferma a me"}, "length")
ver(d.get("tagliata") is True and not d.get("passo_tagliato") and d["choices"][0]["message"]["content"].endswith("a me"),
    "riserva tagliata nel testo: segnata come tagliata")
ver(provider_ai.con_avviso_tagliata(d["choices"][0]["message"]["content"], bool(d.get("passo_tagliato"))).endswith(TAGLIATA),
    "riserva: con il segno, a chi risponde basta una riga per avvisare l'utente")
d = riserva({"role": "assistant", "content": None,
             "tool_calls": [chiamata("cerca_web", '{"domanda": "meteo"}'), chiamata("leggi_pagina", '{"url": "https://esem', "c2")]}, "length")
ver(d.get("passo_tagliato") is True and [c["function"]["name"] for c in d["choices"][0]["message"]["tool_calls"]] == ["cerca_web"],
    "riserva: lo strumento intero resta, quello tagliato no")
d = riserva({"role": "assistant", "content": None, "tool_calls": [chiamata("cerca_web", '{"domanda": "meteo"}')]}, "tool_calls")
ver("tagliata" not in d and len(d["choices"][0]["message"]["tool_calls"]) == 1, "riserva non tagliata: tutto com'era")
d = riserva({"role": "assistant", "content": None, "tool_calls": [chiamata("cerca_web", '{"domanda": "met')]}, "stop")
ver("tagliata" not in d and len(d["choices"][0]["message"]["tool_calls"]) == 1,
    "riserva non tagliata con argomenti rotti: non e' un taglio, decide chi chiama come prima")
d = riserva({"role": "assistant", "content": "<think>ci penso</think>Ciao!"}, "stop")
ver(d["choices"][0]["message"]["content"] == "Ciao!" and "tagliata" not in d, "riserva: il pensiero grezzo si toglie come prima")
prossima[0] = {"errore": "strano"}
ver(asyncio.run(provider_ai.chiama(FINTO, [{"role": "user", "content": "ciao"}], "m", None)) == {"errore": "strano"},
    "riserva: una risposta senza «choices» passa com'e', senza errori")


# --- 4. Il modello a pagamento: stop_reason «max_tokens».
def testo(t):
    return types.SimpleNamespace(type="text", text=t)


def uso(id_, nome, dati):
    return types.SimpleNamespace(type="tool_use", id=id_, name=nome, input=dati)


def risposta(stop, *blocchi):
    return types.SimpleNamespace(stop_reason=stop, content=list(blocchi), model="modello-finto", usage=None)


pensiero = types.SimpleNamespace(type="thinking", thinking="ci penso")
r = provider_claude._risposta_openai(risposta("max_tokens", pensiero, testo("Capitolo 1. C'era una vol")))
msg = r["choices"][0]["message"]
ver(msg["content"] == "Capitolo 1. C'era una vol\n\n" + TAGLIATA and r.get("tagliata") is True and "tool_calls" not in msg,
    "a pagamento, testo tagliato: in fondo c'e' la riga che lo dice", msg)
r = provider_claude._risposta_openai(risposta("max_tokens", testo("Salvo il documento."), uso("tagliato_1", "crea_documento", {"titolo": "Lib"})))
msg = r["choices"][0]["message"]
ver("tool_calls" not in msg and "tagliato_1" not in provider_claude._BLOCCHI,
    "a pagamento, strumento tagliato a meta': non parte (argomenti incompleti)")
ver(msg["content"].startswith("Salvo il documento.") and msg["content"].endswith(PASSO) and r.get("tagliata") is True,
    "a pagamento, strumento tagliato: la riga dice che si e' fermato prima di finire", msg)
r = provider_claude._risposta_openai(risposta("max_tokens", pensiero))
ver(r["choices"][0]["message"]["content"] == PASSO and r.get("tagliata") is True,
    "a pagamento, tagliata prima di scrivere: la riga al posto di una risposta vuota")
r = provider_claude._risposta_openai(risposta("end_turn", pensiero, testo("Risposta finita.")))
ver(r["choices"][0]["message"]["content"] == "Risposta finita." and "tagliata" not in r, "a pagamento, risposta finita: niente riga in piu'")
r = provider_claude._risposta_openai(risposta("tool_use", testo("Cerco."), uso("intero_1", "cerca_web", {"domanda": "meteo Roma"})))
msg = r["choices"][0]["message"]
ver(msg["content"] == "Cerco." and json.loads(msg["tool_calls"][0]["function"]["arguments"]) == {"domanda": "meteo Roma"}
    and "tagliata" not in r and "intero_1" in provider_claude._BLOCCHI, "a pagamento, strumento intero: parte come prima")
r = provider_claude._risposta_openai(risposta("refusal"))
ver("non posso portarla avanti" in r["choices"][0]["message"]["content"] and "«continua»" not in r["choices"][0]["message"]["content"],
    "a pagamento, richiesta rifiutata: la frase di prima, senza la riga")

# --- 5. Tutta la chiamata (flusso finto): la riga arriva in fondo alla risposta, dopo il testo gia' mostrato.
provider_claude.disponibile = lambda: True
provider_claude._conta = lambda *a, **k: 0.0
crediti.riserva_claude = lambda *a, **k: 0
crediti.libera_claude = lambda *a, **k: None
addebiti: list = []


async def addebito_finto(*a, **k):
    addebiti.append(a)


crediti.addebita_dollari = addebito_finto
mostrati: list = []


async def flusso_finto(anthropic, parametri, su_testo, veloce, piu_forte=False):
    su_testo("Capitolo 1. C'era una vol")
    return risposta("max_tokens", testo("Capitolo 1. C'era una vol"))


provider_claude._flusso = flusso_finto
r = asyncio.run(provider_claude.chiama([{"role": "user", "content": "Scrivimi un libro intero"}], veloce=True,
                                       su_testo=mostrati.append))
ver(r["choices"][0]["message"]["content"] == "Capitolo 1. C'era una vol\n\n" + TAGLIATA and r.get("tagliata") is True,
    "chiamata intera: la risposta finale ha il testo e la riga")
ver(mostrati == ["Capitolo 1. C'era una vol"] and len(addebiti) == 1, "chiamata intera: testo mostrato una volta, addebito fatto come prima")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
