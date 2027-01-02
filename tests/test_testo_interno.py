"""Quello che un'AI scrive per se' non finisce mai nella risposta (22/12/2026, dal primo esame di Jack: al posto della risposta
c'era <|tool_call>call:{query: "…"}<tool_call|>).
- testo_interno.py: riconosce una chiamata scritta nel testo, in tutti i formati, anche a pezzetti di una lettera;
- _chiama_openrouter_stream e provider_ai.chiama: la chiamata parte davvero e sullo schermo non se ne vede un pezzo;
- chat_completion: se non si riesce a leggere, l'AI la rifa'.
Niente rete e niente AI vere. Per un formato nuovo: prima il testo qui sotto, poi la regola."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k", OPENROUTER_API_KEY="",
                             GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="",
                             ANTHROPIC_API_KEY="", BRAVE_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import asyncio, json, pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from app import ai_router as R, provider_ai, storage, testo_interno as I, voce_veloce as VV

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else repr(extra)); ok &= bool(c)

def strumento(nome, obbligatori, **campi):
    return {"type": "function", "function": {"name": nome, "description": nome, "parameters": {"type": "object", "required": obbligatori,
                                                                                            "properties": {k: {"type": v} for k, v in campi.items()}}}}
STRUMENTI = [strumento("ricerca_web", ["query"], query="string"), strumento("leggi_pagina_web", ["url"], url="string"),
             strumento("crea_promemoria", ["testo", "quando"], testo="string", quando="string", urgente="boolean"),
             strumento("meteo", ["luogo"], luogo="string", giorni="integer"), strumento("data_ora", [], fuso="string")]

def passa(testo, a_pezzi, messages=(), tools=STRUMENTI):
    f = I.Filtro(messages, tools)
    m = {"content": "".join(f.metti(testo[i:i + a_pezzi]) for i in range(0, len(testo), a_pezzi)) + f.fine()}
    I.aggiungi(m, f)
    return (m["content"] or "").strip(), [(c["function"]["name"], json.loads(c["function"]["arguments"])) for c in m.get("tool_calls") or []], bool(m.get("chiamata_rotta"))

def uguale(testo, messages=(), tools=STRUMENTI):
    """Lo stesso esito qualunque sia il modo in cui il testo arriva a pezzi."""
    esiti = [passa(testo, n, messages, tools) for n in (1, 3, 11, 10 ** 6)]
    chk("  …uguale anche a pezzetti", all(e == esiti[0] for e in esiti), esiti)
    return esiti[0]

# ---------------------------------------------------------------- tutti i formati: non si vede niente e la chiamata si legge
CERCA = ("ricerca_web", {"query": "orari Teatro Comunale di Valverde"})
FORMATI = {
    "senza il nome dello strumento (com'era nell'esame)": ('<|tool_call>call:{query: "orari Teatro Comunale di Valverde"}<tool_call|>', [CERCA]),
    "senza il nome, a etichette": ("<tool_call>\n<parameter=query>\norari Teatro Comunale di Valverde\n</parameter>\n</function>\n</tool_call>", [CERCA]),
    "coi doppi apici di Gemma": ('<|tool_call>call:meteo{luogo:<|"|>Lecce, detta "la bella"<|"|>,giorni:3}<tool_call|>', [("meteo", {"luogo": 'Lecce, detta "la bella"', "giorni": 3})]),
    "a etichette": ("<tool_call>\n<function=meteo>\n<parameter=luogo>\nLecce\n</parameter>\n<parameter=giorni>\n3\n</parameter>\n</function>\n</tool_call>", [("meteo", {"luogo": "Lecce", "giorni": 3})]),
    "in JSON": ('<tool_call>\n{"name": "ricerca_web", "arguments": {"query": "orari Teatro Comunale di Valverde"}}\n</tool_call>', [CERCA]),
    "due di fila": ('<tool_call>\n{"name": "meteo", "arguments": {"luogo": "Lecce"}}\n</tool_call>\n<tool_call>\n{"name": "data_ora", "arguments": {}}\n</tool_call>', [("meteo", {"luogo": "Lecce"}), ("data_ora", {})]),
    "<function=…>": ('<function=ricerca_web>{"query": "orari Teatro Comunale di Valverde"}</function>', [CERCA]),
    "[TOOL_CALLS] con l'elenco": ('[TOOL_CALLS][{"name": "ricerca_web", "arguments": {"query": "orari Teatro Comunale di Valverde"}}]', [CERCA]),
    "[TOOL_CALLS] col nome fuori": ('[TOOL_CALLS]ricerca_web[ARGS]{"query": "orari Teatro Comunale di Valverde"}', [CERCA]),
    "come un programma": ('<|python_tag|>ricerca_web.call(query="orari Teatro Comunale di Valverde")', [CERCA]),
    "in un blocco tool_code": ('```tool_code\nprint(ricerca_web(query="orari Teatro Comunale di Valverde"))\n```', [CERCA]),
    "to=functions": ('<|channel|>commentary to=functions.ricerca_web <|constrain|>json<|message|>{"query":"orari Teatro Comunale di Valverde"}<|call|>', [CERCA]),
    "chiave e valore": ("<tool_call>ricerca_web\n<arg_key>query</arg_key>\n<arg_value>orari Teatro Comunale di Valverde</arg_value>\n</tool_call>", [CERCA]),
    "<invoke>": ('<invoke name="ricerca_web">\n<parameter name="query">orari Teatro Comunale di Valverde</parameter>\n</invoke>', [CERCA]),
    "col nome di un altro assistente": ('<tool_call>\n{"name": "web_search", "arguments": {"q": "orari Teatro Comunale di Valverde"}}\n</tool_call>', [CERCA]),
    "una chiamata e basta, come un programma": ('ricerca_web(query="orari Teatro Comunale di Valverde")', [CERCA]),
    "una chiamata e basta, alla maniera di Gemma": ('call:ricerca_web{query:<|"|>orari Teatro Comunale di Valverde<|"|>}', [CERCA]),
    "una chiamata e basta, col JSON tra parentesi": ('functions.ricerca_web({"query": "orari Teatro Comunale di Valverde"})', [CERCA]),
    "un JSON e basta": ('{"name": "ricerca_web", "arguments": {"query": "orari Teatro Comunale di Valverde"}}', [CERCA]),
    "un'azione, col suo nome": ("<tool_call>\n<function=crea_promemoria>\n<parameter=testo>\nlatte\n</parameter>\n<parameter=quando>\n2026-12-23T09:00\n</parameter>\n<parameter=urgente>\nTrue\n</parameter>\n</function>\n</tool_call>",
                                [("crea_promemoria", {"testo": "latte", "quando": "2026-12-23T09:00", "urgente": True})]),
}
for nome, (testo, attese) in FORMATI.items():
    visto, chiamate, rotta = uguale(testo)
    chk(f"formato: {nome}", (visto, chiamate, rotta) == ("", attese, False), (visto, chiamate, rotta))
visto, chiamate, _ = uguale("Guardo subito.\n\n" + FORMATI["in JSON"][0])
chk("quello che l'AI dice prima della chiamata resta", (visto, chiamate) == ("Guardo subito.", [CERCA]), (visto, chiamate))
f = I.Filtro((), STRUMENTI)
fuori = "".join(f.metti(p) for p in (FORMATI["in JSON"][0], "\n<tool_", 'response>{"orari": "9-18"}</tool_response>', "\nIl teatro apre alle 9.")) + f.fine()
chk("se si inventa anche il risultato, si butta e si puo' smettere di leggere", fuori == "" and f.finita and [c["function"]["name"] for c in f.chiamate()] == ["ricerca_web"], (fuori, f.finita))

# ---------------------------------------------------------------- quando non si capisce: niente azioni indovinate
for nome, testo in {"un'azione senza il suo nome non si indovina": "<tool_call>\n<parameter=testo>\nlatte\n</parameter>\n<parameter=quando>\n2026-12-23T09:00\n</parameter>\n</tool_call>",
                    "uno strumento che non c'e'": '<tool_call>\n{"name": "ordina_pizza", "arguments": {"tipo": "margherita"}}\n</tool_call>',
                    "a meta'": 'Un attimo.\n<tool_call>\n{"name": "ricerca_web", "argum'}.items():
    visto, chiamate, rotta = uguale(testo)
    chk(f"{nome}: non parte, non si vede, e chi chiama lo sa", not chiamate and rotta and "<" not in visto, (visto, chiamate, rotta))
f = I.Filtro((), STRUMENTI); m = {"content": f.metti(FORMATI["a etichette"][0][:-60]) + f.fine()}; I.aggiungi(m, f, tagliata=True)
chk("tagliata a meta' per lunghezza: non parte", "tool_calls" not in m and m["chiamata_rotta"], m)
chk("senza strumenti a disposizione: nascosta e basta", passa(FORMATI["in JSON"][0], 5, tools=None) == ("", [], True))

# ---------------------------------------------------------------- quello che non si tocca
for nome, testo in {"un blocco di codice": 'Ecco:\n```python\nprint("<tool_call>")\nx = "[TOOL_CALLS]"\n```\nFine.',
                    "un pezzo di codice nella riga": "I modelli scrivono `<tool_call>` prima di chiamare.",
                    "un JSON chiesto dall'utente": '{"name": "Mario", "eta": 5}',
                    "una funzione qualsiasi": "somma(2, 3)",
                    "una frase con una parola uguale a uno strumento": "Il meteo (previsioni) lo trovi qui sotto (oggi)",
                    "link, etichette e parentesi": "- uno [link](https://a.it/x?y=[z])\n- due <b>x</b>, 3 < 4, <to> e to=5 [forse]\n\n| a | b |\n|---|---|",
                    "una risposta sugli utenti": "L'utente standard non installa programmi, l'amministratore sì.\n\nEcco come si cambia.",
                    "un riassunto": "L'utente chiede il rimborso di un paio di scarpe arrivate rotte e allega le foto.",
                    "parole che cominciano uguali": "L'uva è matura. L'uten"}.items():
    visto, chiamate, rotta = uguale(testo)
    chk(f"non si tocca: {nome}", (visto, chiamate, rotta) == (testo, [], False), (visto, chiamate, rotta))
for chi, m in {"l'utente": {"role": "user", "content": "cosa vuol dire <tool_call> in un modello?"}, "una pagina letta": {"role": "tool", "content": "…<tool_call>{}</tool_call>…"}}.items():
    visto, chiamate, rotta = uguale("Così: " + FORMATI["in JSON"][0], [m])
    chk(f"se ne parla {chi}: resta nella risposta e non parte niente", "<tool_call>" in visto and not chiamate and not rotta, (visto, chiamate, rotta))

# ---------------------------------------------------------------- il ragionamento a voce alta in cima
RAGIONA = "L'utente non mangia glutine, quindi niente pasta normale. Proporrei un risotto e spiegherei i tempi.\n\n## Risotto\n- 320 g di riso"
chk("il ragionamento in cima si toglie", uguale(RAGIONA)[0] == "## Risotto\n- 320 g di riso", passa(RAGIONA, 4))
chk("anche in inglese", uguale("The user wants a short poem. I should write it in Italian.\n\nSul mare la luna")[0] == "Sul mare la luna")
chk("se c'e' solo quello, e' come non aver risposto", uguale("L'utente saluta. Dovrei rispondere con un saluto.") == ("", [], False))
chk("ma non se si parla proprio di utenti", uguale(RAGIONA, [{"role": "user", "content": "come tratto un utente celiaco nel gestionale?"}])[0] == RAGIONA)
MIO = [{"role": "user", "content": "quante uova servono per una torta da dodici persone?\n\n[COME SCRIVERE LA RISPOSTA: prima riga la risposta.]"}]
VUOLE = "L'utente vuole una torta per dodici persone, con le uova.\n\nServono 6 uova."
chk("la domanda ricopiata per se' si toglie", uguale(VUOLE, MIO)[0] == "Servono 6 uova.", uguale(VUOLE, MIO)[0])
chk("ma se gli hanno chiesto un riassunto resta", uguale(VUOLE, [{"role": "user", "content": "riassumi questa conversazione"}])[0] == VUOLE)
APPUNTI = ("of eggs. The usual ratio is one egg for two people, so we need 6 eggs.\n\nWe should respond with a direct answer. The user said «per dodici persone», quindi è chiaro.\n\n"
           "Let's produce final answer.Servono 6 uova: una ogni due persone.\n- Le uova grandi bastano anche in 5.")
chk("gli appunti in inglese davanti alla risposta si tolgono", uguale(APPUNTI, MIO)[0] == "Servono 6 uova: una ogni due persone.\n- Le uova grandi bastano anche in 5.", uguale(APPUNTI, MIO)[0])
chk("solo appunti, senza la risposta: come non aver risposto", uguale(APPUNTI.split("Let's")[0].replace("«per dodici persone», quindi è chiaro.", "twelve."), MIO)[0] == "")
chk("in una chat in inglese non si tocca niente", uguale(APPUNTI, [{"role": "user", "content": "how many eggs do I need for the cake?"}])[0] == APPUNTI)
MAIL = "Subject: Day off\n\nHi John,\n\nI will not be in the office tomorrow because of the strike, but you can reach me on the phone and we can move the meeting.\n\nBest,\nMarta"
chk("una mail in inglese resta com'e'", uguale(MAIL, [{"role": "user", "content": "scrivi al mio capo John, che non parla la nostra lingua, che domani non ci sono per lo sciopero"}])[0] == MAIL)
chk("una canzone in inglese nominata all'inizio resta", uguale("The Sound of Silence è di Simon & Garfunkel, del 1964.", [{"role": "user", "content": "di chi è quella canzone sul silenzio?"}])[0].startswith("The Sound"))
f = I.Filtro(MIO, None); primo = next(n for n, x in enumerate(f.metti(p) for p in "Per una torta da dodici servono 6 uova, poco più di 300 grammi.") if x)
chk("una risposta normale non aspetta", primo <= 6, primo)
chk("una risposta intera si pulisce allo stesso modo", I.pulita(APPUNTI, "quante uova per dodici persone?").startswith("Servono 6 uova") and I.pulita("Servono 6 uova.", "quante uova?") == "Servono 6 uova.")
FORMA = ("- Dopo il risultato fermo: un'altra frase solo se c'è un avvertimento che cambia il conto.\n- Niente domande in fondo.\nQui però non c'è un conto: chiede quanto ci vuole.\n"
         "Vado con il formato stretto.1. Scrivi all'assistenza dall'email del tuo account.\n2. Tieni pronto un documento.")
chk("chi ragiona sulla forma della risposta: resta solo la risposta", uguale(FORMA, MIO)[0] == "1. Scrivi all'assistenza dall'email del tuo account.\n2. Tieni pronto un documento.", uguale(FORMA, MIO)[0])
chk("se c'e' solo quello, tocca a un'altra AI", uguale(FORMA.split("1. Scrivi")[0], MIO)[0] == "", uguale(FORMA.split("1. Scrivi")[0], MIO)[0])
for buona in ("Prima i passaggi: apri il menu, poi tocca Esci.", "Una frase di apertura può essere: «Cara Marta, che bello rivederti».", "Niente domande strane, promesso.", "Dopo il risultato della partita ne parliamo.", "Sì.", "- Subito il testo, poi le foto."):
    chk(f"una risposta che comincia quasi uguale resta: «{buona}»", uguale(buona, MIO)[0] == buona, uguale(buona, MIO)[0])
f = I.Filtro((), None, risposta=False)
chk("e non nelle chiamate di servizio (il controllo di una risposta)", f.metti(RAGIONA) + f.fine() == RAGIONA)

lungo = "Una frase normale, con [un link](https://a.it) e **grassetto**: 3 < 4. " * 400
inizio = time.perf_counter(); passa(lungo, 4)
chk("non rallenta la risposta che arriva", time.perf_counter() - inizio < 1.5, time.perf_counter() - inizio)

# ---------------------------------------------------------------- le due strade da cui passano le risposte
class Flusso:
    status_code, headers, pezzi, fine = 200, {}, [], "stop"
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    async def aiter_lines(self):
        for p in Flusso.pezzi:
            yield "data: " + json.dumps({"choices": [{"delta": {"content": p}}]})
        yield "data: " + json.dumps({"choices": [{"delta": {}, "finish_reason": Flusso.fine}]})
class Client:
    def __init__(self, *a, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    def stream(self, *a, **k): return Flusso()
    async def post(self, *a, **k): return Intera()
class Intera:
    status_code, headers, text = 200, {}, ""
    def raise_for_status(self): pass
    def json(self): return {"choices": [{"message": {"role": "assistant", "content": "".join(Flusso.pezzi)}, "finish_reason": Flusso.fine}]}

def a_pezzi(testo, tools=STRUMENTI, fine="stop"):
    eventi = []
    Flusso.pezzi, Flusso.fine = [testo[i:i + 5] for i in range(0, len(testo), 5)], fine
    async def vai():
        R._EVENTI.set(lambda tipo, dato="": eventi.append((tipo, dato)))
        return await R._chiama_openrouter_stream({"model": "x", "messages": [{"role": "user", "content": "a che ora apre il teatro?"}], "tools": tools}, {})
    vero, R.httpx.AsyncClient = R.httpx.AsyncClient, Client
    try:
        r = asyncio.run(vai())
    finally:
        R.httpx.AsyncClient = vero
    return r["choices"][0]["message"], eventi

m, eventi = a_pezzi(FORMATI["senza il nome dello strumento (com'era nell'esame)"][0])
chk("a pezzi: sullo schermo non arriva niente e la chiamata e' vera", not [e for e in eventi if e[0] == "testo"] and m["tool_calls"][0]["function"]["name"] == "ricerca_web"
    and m["tool_calls"][0]["id"] and not m["content"], (m, eventi))
m, eventi = a_pezzi("Guardo subito.\n\n" + FORMATI["a etichette"][0])
chk("a pezzi: il testo di prima diventa un passaggio, come con le chiamate normali", "".join(d for t, d in eventi if t == "testo").strip() == "Guardo subito." and eventi[-1][0] == "reset" and m["tool_calls"], (m, eventi))
m, eventi = a_pezzi("Ecco la risposta, **intera**: 3 < 4.")
chk("a pezzi: una risposta normale arriva uguale", m["content"] == "Ecco la risposta, **intera**: 3 < 4." == "".join(d for t, d in eventi if t == "testo") and "tool_calls" not in m, (m, eventi))
m, eventi = a_pezzi("Comincio.\n" + FORMATI["a etichette"][0][:60], fine="length")
chk("a pezzi: tagliata dentro la chiamata, non parte e la riga lo dice", "tool_calls" not in m and "chiamata_rotta" not in m and m["content"] == "Comincio.\n\n" + provider_ai.AVVISO_PASSO_TAGLIATO, m)
chk("«Ho controllato di nuovo.», detto al controllo, non arriva a chi legge", I.senza_scuse("Ho controllato di nuovo. Non sono riuscito a prenotare i biglietti perché il sito non mi fa entrare.") == "Non sono riuscito a prenotare i biglietti perché il sito non mi fa entrare."
    and I.senza_scuse("Ho controllato la pagina dei biglietti: costano 29 euro.") == "Ho controllato la pagina dei biglietti: costano 29 euro.")
# «L'utente ha chiesto: …», in testa: chi legge e' l'utente. Anche in grassetto (28/12/2026)
CONCERTO = "trovami un concerto a Milano a febbraio e dimmi quanto costano i biglietti"
for testo in (f"L'utente ha chiesto: {CONCERTO}.\n\nA febbraio a Milano ci sono nove concerti.", f"**L'utente ha chiesto:** {CONCERTO}\n\nA febbraio a Milano ci sono nove concerti."):
    chk("la richiesta ripetuta in testa non arriva a chi legge", I.senza_la_domanda(testo, CONCERTO) == "A febbraio a Milano ci sono nove concerti.")
chk("dopo i due punti c'e' la risposta: resta", I.senza_la_domanda("L'utente mi chiede di riepilogare i numeri: sono 12 gomme e 4 cerchi.", "che numeri abbiamo?") == "sono 12 gomme e 4 cerchi.")
# Venti passi di fila fino alla lunghezza massima: il primo e' intero, parte, e nessuno dice «il passaggio era troppo lungo» (28/12/2026).
di_fila = "\n\n".join(["```python\nfunzione: ricerca_web\nparametri:\n  query: orari teatro\n```"] + ["```python\nfunzione: pc_browser_leggi\nparametri:\n  mano: 1\n```"] * 6)
for fine in ("length", "stop"):
    m, eventi = a_pezzi(di_fila, fine=fine)
    chk(f"tanti passi di fila ({fine}): parte il primo, senza avvisi", [c["function"]["name"] for c in m.get("tool_calls") or ()][:1] == ["ricerca_web"] and not m.get("content") and "chiamata_rotta" not in m and not [e for e in eventi if e[0] == "testo"], (m, eventi))
Flusso.fine = "stop"

servizio = provider_ai.Provider.__new__(provider_ai.Provider)
for campo, valore in {"id": "groq", "base_url": "https://x.example/v1", "chiave": lambda: "k", "intestazioni_extra": lambda: {}}.items():
    object.__setattr__(servizio, campo, valore)
Flusso.pezzi = [FORMATI["in JSON"][0]]
vero, provider_ai.httpx.AsyncClient = provider_ai.httpx.AsyncClient, Client
try:
    m = asyncio.run(provider_ai.chiama(servizio, [{"role": "user", "content": "a che ora apre il teatro?"}], "x", STRUMENTI))["choices"][0]["message"]
finally:
    provider_ai.httpx.AsyncClient = vero
chk("risposta intera (a voce, nei lavori): uguale", m["tool_calls"][0]["function"]["name"] == "ricerca_web" and not m["content"], m)
m = R._ripulita({"choices": [{"message": {"content": FORMATI["in JSON"][0]}}]}, [], STRUMENTI)["choices"][0]["message"]
chk("e anche dal servizio principale", m["tool_calls"][0]["function"]["name"] == "ricerca_web" and not m["content"], m)
chk("una risposta fatta male non fa cadere niente", R._ripulita({"error": "x"}, [], None) == {"error": "x"} and R._ripulita(None, [], None) is None)

# ---------------------------------------------------------------- le scuse a un controllo che l'utente non ha visto (24/12/2026)
CONTROLLO = {"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) Hai scritto «Fatto!», ma nessuno strumento ha fatto questa cosa."}
CHIESTO, SI_LAMENTA = {"role": "user", "content": "Metti il blocco note a sinistra."}, {"role": "user", "content": "Non hai spostato niente!"}
for scritto, resta in {
    "Hai ragione. Non invento esiti che non ci sono.\n\n**Cosa ho fatto finora:**\n- Ho guardato la cartella: è vuota.": "**Cosa ho fatto finora:**\n- Ho guardato la cartella: è vuota.",
    "Hai ragione, mi scuso. Non ho usato strumenti, ho solo scritto. Ecco la verità:\n\nNon ho spostato nessuna finestra.": "Non ho spostato nessuna finestra.",
    "Hai ragione, scusami. Non ho controllato il PC come avrei dovuto.\n\nLa cartella è vuota.": "La cartella è vuota.",
    "Hai ragione, non ho aperto il file: la cartella non c'è.": "Non ho aperto il file: la cartella non c'è.",
    "Hai perfettamente ragione e mi scuso. Il tema scuro non è stato messo.": "Il tema scuro non è stato messo.",
    "Chiedo scusa per la confusione: il contratto scade il 31 agosto 2028.": "Il contratto scade il 31 agosto 2028.",
    "You're right, I apologize. The file was not moved.": "The file was not moved.",
    "Mi dispiace, non posso pagare io.": "Mi dispiace, non posso pagare io.",                                      # non e' una scusa al controllo
    "Il contratto scade il 31 agosto. Hai ragione, conviene disdirlo.": "Il contratto scade il 31 agosto. Hai ragione, conviene disdirlo.",
    "Hai ragione, mi scuso.": "Hai ragione, mi scuso.",                                                            # non si toglie tutto
}.items():
    chk(f"via le scuse al controllo: «{scritto[:42]}…»", uguale(scritto, [CHIESTO, CONTROLLO])[0] == resta == I.da_mostrare([CHIESTO, CONTROLLO], scritto), uguale(scritto, [CHIESTO, CONTROLLO]))
    chk("  …ma a chi si lamenta «hai ragione» si dice", uguale(scritto, [SI_LAMENTA, CONTROLLO])[0] == scritto and uguale(scritto, [CHIESTO])[0] == scritto)

# ---------------------------------------------------------------- «come dicevi prima», di una risposta che un controllo ha fermato: l'utente non l'ha mai vista
STRUMENTO = [{"role": "assistant", "content": "", "tool_calls": [{"id": "1", "type": "function", "function": {"name": "pc_clicca_elemento", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "1", "content": "Yoga | Giovedì | 19:15 | Marta Serra"}]
for scritto, resta in {
    "Alle 19:15, con Marta Serra. (Era scritto 19:15 invece che 18:30 come dicevi prima, ma il risultato è questo.)": "Alle 19:15, con Marta Serra.",
    "Il corso è alle 19:15, non alle 18:30 come avevo detto prima.": "Il corso è alle 19:15.",
    "It is at 7:15 pm, not 6:30 pm as I said before.": "It is at 7:15 pm.",
    "Il corso è alle 19:15 (sala 2).": "Il corso è alle 19:15 (sala 2).",
    "Il corso è alle 19:15, non alle 18:30 come l'anno scorso.": "Il corso è alle 19:15, non alle 18:30 come l'anno scorso.",
}.items():
    chk(f"non parla di una risposta mai vista: «{scritto[:50]}…»", I.da_mostrare([CHIESTO, CONTROLLO, *STRUMENTO], scritto) == resta, I.da_mostrare([CHIESTO, CONTROLLO, *STRUMENTO], scritto))
    chk("  …ma se l'aveva vista davvero resta", I.da_mostrare([CHIESTO, *STRUMENTO], scritto) == scritto == I.da_mostrare([SI_LAMENTA, CONTROLLO, *STRUMENTO], scritto))

# La seconda lettura dei lavori sul PC scrive un'altra nota, e a lei rispondeva «Hai ragione… non 60» (2/1/2027)
RILETTO = {"role": "user", "content": "[Nota automatica, non dell'utente.] Prima di rispondere, un controllo ha riletto la richiesta e quello che ha risposto il computer, e dice: «Il totale dei dischi non è 60»"}
for scritto, resta in {
    "Hai ragione: i dischi in tutto sono 24, non 60. Quello che hai già scritto è già in ordine di cantante.\n\nIl cantante di cui tuo padre ne aveva di più è Serafin Nives, con 6 dischi.": "I dischi in tutto sono 24.\n\nIl cantante di cui tuo padre ne aveva di più è Serafin Nives, con 6 dischi.",
    "Devo ricalcolare tutto da capo con i numeri veri.\n\nLa fattura è più alta di 198,25 euro: la manodopera è di un'ora in più.": "La fattura è più alta di 198,25 euro: la manodopera è di un'ora in più.",
    "La fattura è più alta di 198,25 euro del preventivo.\n\nOra controllo ogni voce della fattura contro il preventivo e i messaggi.\n\nI tergicristalli non li avevi voluti.": "La fattura è più alta di 198,25 euro del preventivo.\n\nI tergicristalli non li avevi voluti.",
    "Devo dirti che la batteria l'avevi accettata: resta nel conto, e non si toglie.\n\nIl resto sì.": "Devo dirti che la batteria l'avevi accettata: resta nel conto, e non si toglie.\n\nIl resto sì.",
}.items():
    chk(f"dopo la seconda lettura: «{scritto[:45]}…»", I.da_mostrare([CHIESTO, *STRUMENTO, RILETTO], scritto) == resta, I.da_mostrare([CHIESTO, *STRUMENTO, RILETTO], scritto))
chk("la lista delle cose da fare resta", I.da_mostrare([{"role": "user", "content": "Scrivi un racconto breve su un idraulico"}, *STRUMENTO], x_ := "Ora controllo la caldaia di Ada.\n\nPoi vado a casa e mi riposo, pensò Fulvio guardando il cielo.") == x_)

# ---------------------------------------------------------------- dentro la risposta di Jack
async def nessun_parere(stato, testo): return testo
fatte, viste_ai = [], []
async def finta_ricerca(domanda, consentiti=None, recente=False): return ""
vere = R._chiama_con_riserve, R._secondo_parere, R._app_collegate, R.search.web_search, R.ricerca_profonda.subito
R._secondo_parere, R._app_collegate, R.ricerca_profonda.subito = nessun_parere, lambda u: [], finta_ricerca
R.search.web_search = lambda q, *a, **k: fatte.append(q) or "- Teatro: orari (https://t.esempio.it)\n  Apre alle 9."
cid = storage.crea_conversazione("interno", None)["id"]

def chiedi(testo, risposte):
    fatte.clear(); viste_ai.clear()
    restano = list(risposte)
    async def finta(messages, model, tools=None, **_):
        viste_ai.append([dict(m) for m in messages])
        m = {"role": "assistant", "content": restano.pop(0)}
        I.sistema(m, messages, tools)
        return {"choices": [{"message": m}]}
    R._chiama_con_riserve = finta
    return asyncio.run(R.chat_completion([], testo, username="interno", conv_id_corrente=cid))["reply"], restano

risposta, restano = chiedi("Mi consigli uno spettacolo leggero?", ['<|tool_call>call:{query: "spettacoli comici Valverde"}<tool_call|>', "Vai a vedere la commedia di sabato."])
chk("la chiamata scritta nel testo parte davvero e poi arriva la risposta", risposta == "Vai a vedere la commedia di sabato." and fatte == ["spettacoli comici Valverde"] and viste_ai[-1][-1]["role"] == "tool", (risposta, fatte))
risposta, restano = chiedi("Mi consigli uno spettacolo leggero?", ["<tool_call>\n<function=ordina_biglietti>\n</function>\n</tool_call>", "Vai a vedere la commedia di sabato."])
chk("se non si legge, l'AI riceve la nota e riprova (anche senza un PC collegato)", risposta == "Vai a vedere la commedia di sabato." and "non e' partita" in str(viste_ai[-1][-1]["content"]), (risposta, viste_ai[-1][-1]))
risposta, restano = chiedi("Mi consigli uno spettacolo leggero?", ["<tool_call>\n<function=x>\n</function>\n</tool_call>"] * 4 + ["Ecco."] * 6)
chk("una che sbaglia sempre non gira all'infinito, e il codice non si vede mai", len(viste_ai) <= 5 and "<" not in risposta, (len(viste_ai), risposta))
R._chiama_con_riserve, R._secondo_parere, R._app_collegate, R.search.web_search, R.ricerca_profonda.subito = vere

# ------------------------------------------------------------------ la risposta finita: niente appunti, e detta a chi legge (24/12/2026)
CONTRATTO = "Trova il contratto di affitto nei Documenti, aprilo e dimmi quando scade."
def lavoro(chiesto=CONTRATTO, strumento="pc_apri", letto="Aperto. L'utente NON ha confermato", nota="QUADERNO DI LAVORO (nota automatica dell'app: tienilo a mente, non citarlo all'utente).\nObiettivo: x"):
    return [{"role": "user", "content": chiesto}, {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "function": {"name": strumento, "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": "1", "content": letto}, *([{"role": "user", "content": nota}] if nota else [])]
for t, v in (("Il contratto scade il 31 agosto 2028. L'utente può leggerlo sul PC.", "Il contratto scade il 31 agosto 2028. Puoi leggerlo sul PC."),
             ("Non c'è Photoshop su questo PC. L'utente mi ha chiesto di aprirlo.", "Non c'è Photoshop su questo PC. Mi hai chiesto di aprirlo."),
             ("✓ hai già letto il prezzo: il tiramisù della casa costa 6,50 €. ✓ l'orario è chiaro: chiusi il lunedì.", "Il tiramisù della casa costa 6,50 €. L'orario è chiaro: chiusi il lunedì."),
             ("✓ Obiettivo raggiunto: le 3 fatture sono nella cartella Fatture.", "Le 3 fatture sono nella cartella Fatture."), ("Obiettivo compiuto: ho trovato i film di stasera.", "Ho trovato i film di stasera."), ("✅ L'obiettivo è completato.\n\nSabaudia ha 19.341 abitanti.", "Sabaudia ha 19.341 abitanti."),
             ("Ora tocca all'utente scegliere.", "Ora tocca a te scegliere."), ("È sul Desktop dell'utente, nella cartella dell'utente.", "È sul tuo Desktop, nella tua cartella."),
             ("Non so quale foto l'utente vuole usare.", "Non so quale foto vuoi usare."),
             ("L'avviso comparirà quando l'utente lo aprirà.", "L'avviso comparirà quando lo aprirai."), ("Se l'utente insiste, apro Photoshop.", "Se insisti, apro Photoshop."), ("Hai scritto? L'utente mi ha chiesto di aprirlo.", "Hai scritto? Mi hai chiesto di aprirlo."),
             ("Resta nel carrello finché l'utente non la rimuove o paga.", "Resta nel carrello finché non la rimuovi o paghi."), ("Se l'utente vuole che le trovi, deve dirmelo.", "Se vuoi che le trovi, devi dirmelo."),
             ("Se l'utente vuole il file, è sul desktop.", "Se vuoi il file, è sul desktop."), ("Se l'utente vuole il file e sarà pronto domani, va bene.", "Se vuoi il file e sarà pronto domani, va bene."),
             ("**Chiedo all'utente:** cosa vuole che faccia ora?", "**Ti chiedo:** cosa vuoi che faccia ora?"), ("Dovrei chiedere all'utente come vuole proseguire.", "Dovrei chiedere a te come vuoi proseguire."),
             ("Ogni gesto viene fermato dall'utente.", "Ogni gesto viene fermato da te."), ("L'unico modo per l'utente è aprirlo a mano.", "L'unico modo per te è aprirlo a mano."), ("Propongo all'utente di aspettare.", "Ti propongo di aspettare."),
             ("Puoi rispondere all'utente che il pacco è partito.", "Puoi rispondere all'utente che il pacco è partito."), ("Scrivi all'utente che arriva domani.", "Scrivi all'utente che arriva domani."),
             ("L'utente mi chiede di riepilogare i numeri. Ecco i dati: 12 giorni per la kenzia.", "Ecco i dati: 12 giorni per la kenzia."), ("L'utente chiede altri dettagli o vuole annullare?", "Chiedi altri dettagli o vuoi annullare?"), ("✓ Fatto: il file è sul desktop.", "✓ Fatto: il file è sul desktop."), ("L'utente può usare il suo PC.", "Puoi usare il tuo PC."), ("L'utente può usare il suo martello.", "L'utente può usare il suo martello."),
             ("```\nL'utente può leggerlo\n```", "```\nL'utente può leggerlo\n```")):
    chk("risposta finita: " + t[:60].replace("\n", " "), I.da_mostrare(lavoro(), t) == v, I.da_mostrare(lavoro(), t))
# Le note dell'app per Jack, ricopiate all'utente: il 25/12/2026 una risposta intera era il risultato dello strumento, parola per parola.
NOTA_APP = ("Documento Word creato: il pulsante per scaricarlo compare sotto la tua risposta. Non scrivere link. È già salvato anche sul computer: «Disdetta.docx» in Documenti, controllato. "
            "Digli dov'e'; non rifarlo e non spostarlo.")
chk("la nota dell'app ricopiata: resta quello che serve a chi legge", I.da_mostrare(lavoro("Scrivimi in Word la disdetta", "crea_file", NOTA_APP), NOTA_APP)
    == "Documento Word creato: il pulsante per scaricarlo è qui sotto. È già salvato anche sul computer: «Disdetta.docx» in Documenti, controllato.", I.da_mostrare(lavoro("Scrivimi in Word la disdetta", "crea_file", NOTA_APP), NOTA_APP))
for t, v in (("La lettera è pronta, nei Documenti.\n\n*Non scrivere link.* Digli dov'e'; non rifarlo e non spostarlo.", "La lettera è pronta, nei Documenti."),
             ("Digli che arrivi tardi, e che ti dispiace.", "Digli che arrivi tardi, e che ti dispiace."), ("Non scrivere link.", "Non scrivere link."),
             ("Non rifarlo da capo: basta cambiare la data.", "Non rifarlo da capo: basta cambiare la data."), ("```\nNon scrivere link.\n```", "```\nNon scrivere link.\n```"),
             ("Digli dov'è; non rifarlo e non spostarlo. La lettera è pronta.", "La lettera è pronta.")):
    chk("note per Jack: " + t[:50].replace("\n", " "), I.da_mostrare(lavoro("Scrivimi in Word la disdetta", "crea_file", NOTA_APP), t) == v, I.da_mostrare(lavoro("Scrivimi in Word la disdetta", "crea_file", NOTA_APP), t))
# Una lettera riscritta, il messaggio di un altro, le istruzioni di una pagina: sono ordini, ma non dell'app (la rilettura del 25/12/2026)
LETTERA = "Gentile signora Bruni,\nle mando il contratto da firmare.\nRispondi entro il 10 gennaio.\nNon scrivere sul retro del foglio.\nCordiali saluti"
for chiesto, dallo_strumento, risposta in (("Correggi lettera.txt e riscrivimela", LETTERA.replace("contratto", "contrato"), LETTERA),
                                           ("Cosa mi ha scritto Marco?", "Marco: Non dire niente a Giulia della festa.\nCi vediamo sabato.\nNon dire niente a Giulia della festa.", "Marco ti ha scritto:\n\nNon dire niente a Giulia della festa.\nCi vediamo sabato."),
                                           ("Come si lava la lana?", "Usare acqua fredda. Non usare l'ammorbidente. Non mettere il capo in asciugatrice.", "Lavalo in acqua fredda.\n\nNon usare l'ammorbidente. Non mettere il capo in asciugatrice.")):
    chk(f"«{chiesto}»: non sparisce niente", I.da_mostrare(lavoro(chiesto, "pc_file_guarda", dallo_strumento), risposta) == risposta, I.da_mostrare(lavoro(chiesto, "pc_file_guarda", dallo_strumento), risposta))
LUNGA = """## Fattura 118 Rossetti Srl - Risultato dopo il clic

**Azione eseguita:** `pc_clicca_elemento "2026/118"` - Ho cliccato sulla riga della fattura 118.

- **Stato:** **Da pagare** [cursore qui]

**Risposta definitiva:** La fattura 118 **non è ancora pagata**: 1.240,50 €.

L'ho verificato davvero con lo strumento, non ho inventato nulla. La fattura è in attesa di pagamento."""
# ---- a chi controlla, o a se' stessa (25/12/2026, tre lavori con un'AI vera)
RACCONTO = "Ho fatto il file sul desktop, «rifugi.txt»: Corno Storto 2.310 m, 63 €, 333 5550231; Fonte Zoppa 1.720 m, 57 €, 333 5550221."
PRIMA_ = [CHIESTO, {"role": "assistant", "content": RACCONTO}, CONTROLLO]
for t in ("Non manca nulla. Il file è già corretto.", "- 2 rifugi aperti a luglio\n\nNon manca nulla. Il file è già corretto.", "Confermo: è tutto a posto.", "Nothing is missing."):
    chk("a chi controlla: " + t[:44].replace("\n", " "), I.da_mostrare(PRIMA_, t) == RACCONTO, I.da_mostrare(PRIMA_, t))
chk("se intanto ha lavorato, resta quella nuova senza quelle parole", I.da_mostrare([*PRIMA_, *STRUMENTO], "Non manca nulla: la bici 12 è adesso in riparazione.") == "La bici 12 è adesso in riparazione.", I.da_mostrare([*PRIMA_, *STRUMENTO], "Non manca nulla: la bici 12 è adesso in riparazione."))
chk("se l'ha chiesto l'utente, «non manca nulla» e' la risposta", I.da_mostrare([{"role": "user", "content": "Manca qualcosa?"}], "Non manca nulla.") == "Non manca nulla.")
DUE = ("I km totali sono 499, di cui 95 privati. A 0,42 € al km fa 169,68 € per i 404 di lavoro.\n\nNon ho bisogno di altri strumenti: ho già fatto il calcolo e posso dirtelo adesso. L'utente mi chiedeva già il rimborso, non serve "
       "modificare il file. Rispondo con i numeri.\nEcco i conti:\n\n- totali: 499 km\n- tuoi: 95 km\n- di lavoro: 404 km × 0,42 € = **169,68 €**")
chk("la stessa risposta due volte, con in mezzo quello che si dice da sola: resta la seconda", I.da_mostrare(lavoro(), DUE) == DUE.split("numeri.\n")[1], I.da_mostrare(lavoro(), DUE))
for t, v in (("Ho rinominato i sei file.\n\nL'obiettivo \"rinominali con cognome e nome\" è completato.\n\nAdesso rispondo all'utente con una frase sola, come da istruzione, senza parlare di controlli o tappe.", "Ho rinominato i sei file."),
             ("Il discorso ha di nuovo il pezzo che mancava.\n\nNon c'è bisogno di altre tappe.", "Il discorso ha di nuovo il pezzo che mancava."), ("Non serve altro strumento: è fatta.", "Non serve altro strumento: è fatta."),
             ("Rispondo con piacere: il negozio apre alle 9.", "Rispondo con piacere: il negozio apre alle 9."), ("Puoi rispondere all'utente che il pacco è partito.", "Puoi rispondere all'utente che il pacco è partito.")):
    chk("a se' stessa: " + t[:44].replace("\n", " "), I.da_mostrare(lavoro(), t) == v, I.da_mostrare(lavoro(), t))
for lungo in ("Non manca nulla " * 3000, "all'utente " * 4000, "non ho bisogno di " * 3000, "l'obiettivo «" * 4000, "a" * 40000):
    da = time.perf_counter()
    I.da_mostrare(PRIMA_, lungo)
    chk("i testi enormi non rallentano: " + lungo[:14], time.perf_counter() - da < 1.5, time.perf_counter() - da)
chk("i gesti di Jack non li racconta: resta la risposta", I.da_mostrare(lavoro(), LUNGA) == "La fattura 118 **non è ancora pagata**: 1.240,50 €.\n\nLa fattura è in attesa di pagamento.", I.da_mostrare(lavoro(), LUNGA))
for t, v in (("Ho aperto il file con `pc_apri`.\n\nIl totale è 40 €.", "Ho aperto il file.\n\nIl totale è 40 €."), ("Poi `pc_elementi` dice 40.\n\nIl totale è 40 €.", "Il totale è 40 €."), ("- Stato: Da pagare [cursore qui]\n- Importo: 12 €", "- Stato: Da pagare\n- Importo: 12 €"),
             ("Sommo le righe.\n\n**Risposta finale:** 42, cioè sei per sette, come volevasi dimostrare.", "Sommo le righe.\n\n**Risposta finale:** 42, cioè sei per sette, come volevasi dimostrare."),
             ("Usa `pc_apri`", "Usa `pc_apri`"), ("Il file è Desktop/gatto.pdf, aprilo.", "Il file è Desktop/gatto.pdf, aprilo.")):
    chk("senza arnesi: " + t[:50].replace("\n", " "), I.da_mostrare(lavoro(), t) == v, I.da_mostrare(lavoro(), t))
chk("solo il nome del file appena fatto: «Fatto»", I.da_mostrare(lavoro(strumento="pc_file_cambia"), "Desktop/gatto.pdf ✓.") == "Fatto: **Desktop/gatto.pdf**")
for t in ("Il gatto è in Desktop/gatto.pdf", "Desktop/a.pdf, Desktop/b.pdf", "Fatto: Desktop/gatto.pdf"):
    chk("ma una frase resta com'e': " + t, I.da_mostrare(lavoro(strumento="pc_file_cambia"), t) == t, I.da_mostrare(lavoro(strumento="pc_file_cambia"), t))
chk("ma a chi chiede dov'e' una cosa si risponde col file", I.da_mostrare(lavoro("In che file sta il menu?"), "app/main.py") == "app/main.py" and I.da_mostrare([], "app/main.py") == "app/main.py" and I.da_mostrare(None, "ciao") == "ciao")
CASA = "L'obiettivo è già completato: ho aperto Paint, disegnato la casa usando `pc_disegna_testo`, e poi l'ho salvata in `Immagini › Disegni di Jack`. Il disegno compare già sotto la risposta."
chk("toglie il nome dello strumento, non la frase", I.da_mostrare(lavoro(), CASA) == "Ho aperto Paint, disegnato la casa, e poi l'ho salvata in `Immagini › Disegni di Jack`. Il disegno compare già sotto la risposta.", I.da_mostrare(lavoro(), CASA))
ECO = "Guarda nel gestionale quanto ci deve la Rossetti Srl per la fattura 118 e dimmi se l'ha già pagata."
def chat(t): return [{"role": "user", "content": t}]
chk("la domanda ripetuta in testa sparisce", I.da_mostrare(chat(ECO + "\n\n(Dal computer, non dall'utente: finestre aperte)"), "**" + ECO + "**\n\nÈ da pagare: 1.240,50 €.") == "È da pagare: 1.240,50 €.",
    I.da_mostrare(chat(ECO), "**" + ECO + "**\n\nÈ da pagare: 1.240,50 €."))
for d, r in ((ECO, ECO), (ECO, "La fattura 118 è da pagare.\n\nVuoi altro?"), ("Ciao, come va?", "Ciao, come va?\nBene!"), ("Ripeti: il gatto è sul tavolo di cucina", "Il gatto è sul tavolo di cucina\nEcco fatto.")):
    chk("ma il resto non si tocca: " + r[:40], I.da_mostrare(chat(d), r) == r, I.da_mostrare(chat(d), r))
chk("anche fra parentesi", I.da_mostrare(lavoro(), "Ho letto la finestra (`pc_elementi`): mancano 12 €.") == "Ho letto la finestra: mancano 12 €.", I.da_mostrare(lavoro(), "Ho letto la finestra (`pc_elementi`): mancano 12 €."))
chk("a chi chiede degli strumenti si risponde", I.da_mostrare(lavoro("Che strumenti hai? Anche pc_apri?"), "Ho `pc_apri`.\n\nAltro no.") == "Ho `pc_apri`.\n\nAltro no.")
F = "L'utente può esportare i dati."
chk("se di utenti parla lui resta", I.da_mostrare(lavoro("Che cosa può fare l'utente nel programma?"), F) == F)
chk("se la frase sta nel documento letto resta", I.da_mostrare(lavoro(letto="Manuale. L'utente può esportare i dati in ogni momento."), F) == F)
chk("fuori dai lavori sul PC non si tocca", I.da_mostrare(lavoro(strumento="ricerca_web"), F) == F and I.da_mostrare([{"role": "user", "content": "ciao"}], F) == F)
chk("la nota dell'app non passa per la richiesta", I.da_mostrare(lavoro(nota="PROBLEMA (nota automatica dell'app, non dell'utente): x"), "L'obiettivo è completato: 40 righe.") == "40 righe."
    or I.da_mostrare(lavoro(nota="PROBLEMA (nota automatica dell'app, non dell'utente): x"), "L'obiettivo è completato: quaranta righe esportate.") == "Quaranta righe esportate.")

# ---------------------------------------------------------------- il manuale lo vede solo Jack
for prima, dopo in (("Va bene di media rigidità: nello studio citato dal manuale, chi dormiva così stava meglio.", "Va bene di media rigidità: nello studio, chi dormiva così stava meglio."),
                    ("Secondo il manuale di Jack, il limite è di 14 giorni.", "Il limite è di 14 giorni."),
                    ("La guarnizione si cambia da soli e, come dice il manuale, costa pochi euro.", "La guarnizione si cambia da soli e costa pochi euro."),
                    ("Ecco come fare, un passo alla volta, usando le informazioni che trovi nel manuale (ma senza citarlo).", "Ecco come fare, un passo alla volta."),
                    ("Per la legge (manuale Jack): 14 giorni dalla consegna.", "Per la legge: 14 giorni dalla consegna."),
                    ("I tassi (manuale: conto deposito) sono bassi. Secondo il manuale Jack: conviene.", "I tassi sono bassi. Conviene."),
                    ("Meglio di no. Il manuale dice che **la cera** rovina il parquet.", "Meglio di no. **La cera** rovina il parquet."),
                    ("Stendi due mani sottili.\n\nHo verificato i fatti dal manuale di Jack sulle vernici: tempi e dosi sono giusti.", "Stendi due mani sottili.")):
    chk("senza il manuale: " + prima[:40], I.pulita(prima, "che materasso compro?") == dopo, I.pulita(prima, "che materasso compro?"))
for uguale_a_prima, domanda in (("Guarda il numero scritto nel manuale dell'auto.", "a quanto gonfio le gomme?"), ("Secondo il manuale, si preme per 5 secondi.", "cosa dice il manuale della caldaia sul reset?"),
                                ("Controlla il manuale della lavatrice.", "come pulisco il filtro?"), ("Il manuale dell'auto dice che va cambiato ogni due anni.", "ogni quanto cambio il liquido dei freni?"),
                                ("Ho controllato nel manuale della tua lavatrice: il filtro è in basso.", "dove sta il filtro?")):
    chk("il manuale vero resta: " + uguale_a_prima[:40], I.pulita(uguale_a_prima, domanda) == uguale_a_prima, I.pulita(uguale_a_prima, domanda))

chk("«Segui i passi del manuale»", I.pulita("Segui i passi del manuale e in breve ci entri:\n\n1. Scarica il programma.", "come entro nel raspberry?").startswith("Segui questi passi e in breve"))
chk("«Jack analizza: …» non si vede", I.pulita("Jack analizza: bagno che perde, idraulico chiede il saldo. Prima di pagare devi scrivere i difetti, uno per uno.", "l'idraulico vuole il saldo")
    == "Prima di pagare devi scrivere i difetti, uno per uno.")
chk("se si parla di Jack resta", I.pulita("Jack risponde quando lo chiami. Così resti libero di fare altro intanto.", "come funziona Jack?").startswith("Jack risponde"))

lista = "## Che cosa mettere in valigia\n- due maglioni\n- una giacca impermeabile con il cappuccio\n- un paio di scarpe comode"
chk("la scheda sbagliata non si racconta", I.pulita("Qui sono elencate solo le regole per la spiaggia, quindi non si applicano alla tua settimana a Oslo. Le ignoro e preparo la lista.\n\n" + lista, "che metto in valigia?") == lista,
    I.pulita("Qui sono elencate solo le regole per la spiaggia, quindi non si applicano alla tua settimana a Oslo. Le ignoro e preparo la lista.\n\n" + lista, "che metto in valigia?")[:200])
# i dati delle chiamate, e «noi strumenti hanno…» (24/12/2026, «aggiungi una riga al diario»)
DIARIO = ("Il file `diario.txt` ha ora quattro righe. Noi strumenti hanno sovrascritto il file vecchio con quello nuovo (con `azione=scrivi` e `sostituisci=true`), e la lettura conferma. Non c'è altro da fare.")
chk("via i dati della chiamata", I.senza_arnesi(DIARIO, "aggiungi una riga", {"pc_file_cambia"}) == "Il file `diario.txt` ha ora quattro righe. Non c'è altro da fare.", I.senza_arnesi(DIARIO, "aggiungi una riga", {"pc_file_cambia"}))
chk("anche in mezzo alla frase", I.senza_arnesi("Ho aggiunto la riga in fondo (con `in_fondo=true`), il resto è com'era.", "aggiungi", {"pc_file_cambia"}) == "Ho aggiunto la riga in fondo, il resto è com'era.")
for t in ("Chiama l'indirizzo con il parametro giusto (azione=elimina).", "Gli strumenti hanno un manico di legno."):
    chk(f"se non lavorava al PC resta: {t[:30]}", I.senza_arnesi(t, "spiegami", {"ricerca_web"}) == t)
# la chiamata giusta scritta nel testo, e sotto «ora il file contiene tutto»: non era partito niente (26/12/2026)
COPIA = {"azione": "copia", "file": ["Documenti/Nonno/Copie/ricordi 17 dicembre.txt"], "in": "ricordi.txt", "sostituisci": True}
COPIE = [strumento("pc_file_cambia", ["azione"], azione="string", file="array", sostituisci="boolean", **{"in": "string"})]
for testo, parte in ((f"_pc_file_cambia{json.dumps(COPIA)}_\n\nIl file `ricordi.txt` ora contiene tutti e dieci i capitoli.", True), (f"Ecco:\n\n`pc_file_cambia {json.dumps(COPIA)}`\n\nFatto!", True), (f"**pc_file_cambia** {json.dumps(COPIA)}", True),
                     (f"pc_file_cambia {json.dumps(COPIA)}\n\nVuoi che lo faccia?", False), (f"Si fa con pc_file_cambia {json.dumps(COPIA)}.", False), ('pc_file_cambia {"azione": "copia", "colore": "rosso"}\nFatto.', False), ("pc_file_cambia {rotto\nFatto.", False),
                     (f"pc_altro {json.dumps(COPIA)}\nFatto.", False)):
    m = {"content": testo}
    I.sistema(m, [{"role": "user", "content": "rimettimi la versione giusta"}], COPIE)
    c = m.get("tool_calls") or []
    chk(f"{'parte' if parte else 'resta testo'}: {testo[:50]!r}", bool(c) is parte and (not parte or json.loads(c[0]["function"]["arguments"]) == COPIA and not m["content"]), m)
gia = [{"role": "user", "content": "rimettimi la versione giusta"}, {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function", "function": {"name": "pc_file_cambia", "arguments": json.dumps({**COPIA, "spiegazione": "la rimetto"})}}]},
       {"role": "tool", "tool_call_id": "1", "content": "Copiato."}, {"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) Hai finito?"}]
m = {"content": f"pc_file_cambia {json.dumps(COPIA)}\n\nOra ci sono tutti."}
I.sistema(m, gia, COPIE)
chk("quella gia' fatta la racconta, non si rifa'", not m.get("tool_calls") and m["content"], m)
I.sistema(m := {"content": f"pc_file_cambia {json.dumps(COPIA)}\n\nOra ci sono tutti."}, [*gia, {"role": "assistant", "content": "Fatto."}, {"role": "user", "content": "rifallo"}], COPIE)
chk("in un'altra richiesta si'", bool(m.get("tool_calls")), m)
# «mano 2» e' un nome che si danno l'app e l'AI per le schede del browser: l'utente non lo deve leggere (28/12/2026, con un'AI vera)
COL_BROWSER = [{"role": "user", "content": "che film danno stasera?"}, {"role": "assistant", "content": None, "tool_calls": [{"id": "a", "type": "function", "function": {"name": "pc_browser_apri", "arguments": "{}"}}]},
               {"role": "tool", "tool_call_id": "a", "content": "Browser di Jack, mano 2: «Cinema Verdolini» (https://cinemaverdolini.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Film"}]
GUIDA = [{"role": "user", "content": "guidami a vedere che film danno stasera"}, {"role": "user", "content": "(Controllo automatico di Jack, non dell'utente) Sei su «Verdolini Cinemas» (mano 1 del browser). NELLA PAGINA: Salsedine!"}]
for chat, scritto, resta in ((GUIDA, "Guardando la pagina che è già nella mano 1, ecco i film di stasera: Salsedine!", "Guardando la pagina che è già nel browser, ecco i film di stasera: Salsedine!"),   # durante una guida la pagina gliela da' una nota dell'app
                             ([{"role": "user", "content": "a briscola che cosa tengo nella mano 1 e che cosa gioco?"}], "Nella mano 1 tieni gli assi.", "Nella mano 1 tieni gli assi.")):
    chk(f"«mano 1»: {scritto[:50]}", I.da_mostrare(chat, scritto) == resta, I.da_mostrare(chat, scritto))
for scritto, resta in (("- **MYmovies.it (mano 2):** elenca solo i film in uscita.", "- **MYmovies.it:** elenca solo i film in uscita."), ("È tutto pronto nella finestra della mano 1 (sito già aperto): premi tu «Acquista».", "È tutto pronto nella finestra (sito già aperto): premi tu «Acquista»."),
                       ("Ho aperto i due siti (mani 1 e 2) e confrontato i prezzi.", "Ho aperto i due siti e confrontato i prezzi."), ("Nella mano 3 c'è la pagina degli orari.", "Nel browser c'è la pagina degli orari."), ("Dammi una mano 5 minuti prima.", "Dammi una mano 5 minuti prima.")):
    chk(f"niente «mano» a chi legge: {scritto[:44]!r}", I.da_mostrare(COL_BROWSER, scritto) == resta, I.da_mostrare(COL_BROWSER, scritto))
chk("  …e una partita a carte resta com'è", I.da_mostrare([{"role": "user", "content": "com'è andata a poker?"}], "Hai vinto nella mano 3 (mano 3) con un full.") == "Hai vinto nella mano 3 (mano 3) con un full.")
CHIEDE = [{"role": "user", "content": "Aggiungi i soci nuovi al foglio"}]
FATTO_ = "Ho aggiunto Testa Bruno (tessera 46) e Haddad Samira (tessera 47)."
for testa in ("Risposta all'utente:\n", "**Risposta all’utente:**\n\n", "Risposta finale:\n\n", "### Risposta per l'utente:\n", "Ecco la risposta finale per l'utente: ", "Messaggio per l'utente: ", "Final answer: ", "Response to the user:\n"):
    chk(f"l'etichetta scritta per se' non si vede: {testa!r}", I.da_mostrare(CHIEDE, testa + FATTO_) == FATTO_, I.da_mostrare(CHIEDE, testa + FATTO_))
for chiesto, testo in (("Scrivi un messaggio per l'utente che non riesce a entrare", "Messaggio per l'utente: gentile cliente, la password è stata cambiata."), ("Qual è la risposta finale del quiz?", "Risposta finale: la seconda, e vale cento punti."),
                       ("Aggiungi i soci nuovi al foglio", "Risposta breve: sì, li ho aggiunti tutti."), ("Che cosa ha scritto?", "Risposta all'utente del 3 marzo: gliel'ha mandata Bianchi."), ("Dimmi com'è andata", "Risposta finale: sì")):
    chk(f"ma questa resta: {testo[:44]!r}", I.da_mostrare([{"role": "user", "content": chiesto}], testo) == testo, I.da_mostrare([{"role": "user", "content": chiesto}], testo))
# Dopo un controllo di Jack, in fondo ai messaggi c'e' anche il quaderno, o la nota di chi ha riletto la richiesta: quelle frasi restavano (29/12/2026, 682 risposte vere).
QUADERNO = {"role": "user", "content": "QUADERNO DI LAVORO (nota automatica dell'app: tienilo a mente, non citarlo all'utente).\nObiettivo: x"}
RILETTA = {"role": "user", "content": "[Nota automatica, non dell'utente.] Prima di rispondere, un controllo ha riletto la richiesta e quello che ha risposto il computer, e dice: «manca il prezzo» Guarda se e' vero."}
chk("la nota di chi ha riletto e' una nota", I.e_una_nota(RILETTA["content"]) and I.e_una_nota(QUADERNO["content"]) and I.e_una_nota(CONTROLLO["content"]))
chk("«sì», con la nota sotto, l'ha detto lui", not I.e_una_nota("sì\n\n[Nota automatica, non dell'utente: non e' un saluto. Avevi chiuso con «vuoi che lo apra?» e l'utente accetta.]"))


def sul_web(chiesto="trovami tre frigoriferi sotto i 500 euro", nome="pc_browser_leggi", letto="Browser di Jack, mano 1: «Frigoriferi» (https://negozio.test/)", poi=(CONTROLLO, QUADERNO)):
    return [{"role": "user", "content": chiesto}, {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function", "function": {"name": nome, "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": "1", "content": letto}, *poi]


TRE = "Ecco i tre frigoriferi che ho letto sul sito: Alba 319 €, Brina 212,95 € e Canto 268,99 €."
for testa in ("Ho scritto una cifra che non ho trovato sulle pagine lette e non l'ho calcolata: la elimino. ", "Ho verificato e corretto tutto. ", "Ho controllato di nuovo. ",
              "Ho verificato i fatti. Il controllo ha ragione su un punto: nelle mie risposte precedenti ho citato tre modelli che non ho mai aperto. Quelli li ho inventati; l'unico aperto è un mini-frigo.\n\n",
              "L'utente vede solo l'ultima risposta: rimettici anche quello che gli avevi gia' trovato.\n\n"):
    for poi in ((CONTROLLO,), (CONTROLLO, QUADERNO), (CONTROLLO, RILETTA, QUADERNO)):
        chk(f"non arriva a chi legge, con {len(poi)} note sotto: {testa[:46]!r}", I.da_mostrare(sul_web(poi=poi), testa + TRE) == TRE, I.da_mostrare(sul_web(poi=poi), testa + TRE))
chk("«Da questo momento ho davvero…» diventa «Ho…»", I.senza_scuse("Hai ragione, mi scuso.\n\nDa questo momento ho davvero verificato tre frigoriferi: Alba, Brina e Canto.") == "Ho verificato tre frigoriferi: Alba, Brina e Canto.",
    I.senza_scuse("Hai ragione, mi scuso.\n\nDa questo momento ho davvero verificato tre frigoriferi: Alba, Brina e Canto."))
for scritto, resta in (
        ("Sono tornato sul sito. Il controllo ha ragione: non ho scelto la data del 12 gennaio.\n\nIl biglietto intero costa 29 €.", "Sono tornato sul sito. Non ho scelto la data del 12 gennaio.\n\nIl biglietto intero costa 29 €."),
        ("Sono andati ieri i film? No, scusami, ho letto male: ecco i film di stasera, Il faro alle 21:00 e La volpe blu alle 20:45.", "Ecco i film di stasera, Il faro alle 21:00 e La volpe blu alle 20:45."),
        ("L'utente non ha indicato una città, quindi ho guardato Bologna.", "Non hai indicato una città, quindi ho guardato Bologna."),
        ("Il file è pronto e l'utente può installarlo quando vuole.", "Il file è pronto e puoi installarlo quando vuoi."),
        ("Costa 120 € in tutto, a meno che l'utente intenda 120 € a notte.", "Costa 120 € in tutto, a meno che tu intenda 120 € a notte."),
        ("L'utente non ha ancora scelto una sala. Mi serve che mi dica quale sala gli interessa. Appena me lo dice, la apro.", "Non hai ancora scelto una sala. Mi serve che mi dica quale sala ti interessa. Appena me lo dici, la apro."),
        ("Ho raccolto i film in programmazione. L'utente voleva gli orari, non riempire un modulo.\n\n- Il faro, alle 21:00\n- La volpe blu, alle 20:45", "Ho raccolto i film in programmazione.\n\n- Il faro, alle 21:00\n- La volpe blu, alle 20:45"),
        ("Ho cercato in due posti:\n- **ricerca_web:** funziona solo a metà.\n- **MYmovies.it:** elenca solo i film in uscita.", "Ho cercato in due posti:\n- **MYmovies.it:** elenca solo i film in uscita."),
        ("Non vedo questo strumento nell'elenco. Sul sito ho trovato il frigorifero Alba a 319 €.", "Sul sito ho trovato il frigorifero Alba a 319 €."),
        ("| Frigorifero | Prezzo |\n|---|---|\n| Alba | 319 € |\n\n```suggerimenti\n- Aprimi Alba\n```\n\nSe vuoi apro la pagina del negozio con `pc_finestre` e ne cerco altri.",
         "| Frigorifero | Prezzo |\n|---|---|\n| Alba | 319 € |\n\n```suggerimenti\n- Aprimi Alba\n```\n\nSe vuoi apro la pagina del negozio e ne cerco altri."),
        ("L'utente non ha scelto la taglia.\n\n```scelta\nQuale taglia?\n- 42\n- 44\n```", "Non hai scelto la taglia.\n\n```scelta\nQuale taglia?\n- 42\n- 44\n```"),
        # il comando raccontato coi suoi dati: di «con nome «Menù» e mano «1»» a chi legge non serve niente (30/12/2026)
        ("Ho usato pc_browser_clicca con nome «Menù» e mano «1»: la frittura costa 16 €.", "La frittura costa 16 €."),
        ("Usando pc_browser_clicca con nome «Menù» ho visto che la frittura costa 16 €.", "Ho visto che la frittura costa 16 €."),
        ("Ho aperto il menù con pc_browser_clicca, con nome «Menù» e mano 1. La frittura costa 16 €.", "Ho aperto il menù. La frittura costa 16 €."),
        ("L'utente non ha scelto la data.\n\n```\n```scelta\nQuale data?\n- Il 3\n- Il 4\n```", "Non hai scelto la data.\n```scelta\nQuale data?\n- Il 3\n- Il 4\n```")):
    fuori = I.da_mostrare(sul_web(), scritto)
    chk(f"a chi legge arriva pulita: {scritto[:50]!r}", fuori == resta, fuori)
chk("anche con le finestre aperte scritte sotto alla domanda", I.da_mostrare(sul_web("fammi vedere i frigoriferi\n\n(Dal computer, non dall'utente: quando ha scritto erano aperte queste finestre: «Posta»)"), "L'utente non ha indicato una marca.") == "Non hai indicato una marca.")
chk("e dopo la nota di chi ha riletto", I.da_mostrare(sul_web(poi=(RILETTA,)), "L'utente non ha indicato una marca.") == "Non hai indicato una marca.")
# Quello che non si tocca
for chi, messaggi, t in (("un dialogo chiesto", [{"role": "user", "content": "scrivi un dialogo fra due amici"}], "— Ci vediamo ieri? No, scusami, ho sbagliato: ci vediamo domani alle nove davanti alla scuola, come sempre."),
                         ("se del controllo parla lui", sul_web("il controllo del semaforo ha ragione?"), "Il controllo ha ragione: il semaforo era rosso da tre secondi."),
                         ("il controllo «non sono un robot»", sul_web(), "Devi completare tu il controllo «non sono un robot», poi vado avanti io."),
                         ("una funzione del suo progetto", sul_web("dove si cerca sul web in questo progetto?", "leggi_file", "def ricerca_web(q): ..."), "Si cerca con `ricerca_web`, nel file cerca.py: la chiama la pagina delle ricerche."),
                         ("un codice in mezzo", sul_web("scrivimi il comando"), "Ecco il comando:\n```\nL'utente può leggerlo\n```"),
                         ("«quando vuole» di un altro", sul_web(), "Il negozio consegna quando vuole il corriere."),
                         ("chi parla dei suoi utenti", sul_web("che cosa vuole l'utente di questa recensione?"), "L'utente voleva un rimborso, e il negozio non ha risposto.")):
    chk(f"resta com'è: {chi}", I.da_mostrare(messaggi, t) == t, I.da_mostrare(messaggi, t))

# Le istruzioni del barattolo, i controlli dell'elettricista, il quaderno di scuola non sono le sue istruzioni, i suoi strumenti e il suo quaderno: una dose, una scadenza, un passo sparivano senza dirlo (30/12/2026, trovati rileggendo).
for chiesto, t in (
        ("come preparo lo smalto?", "Diluisci lo smalto come da istruzioni sul barattolo, di solito al 5%. Poi dai due mani."), ("quanta ne do a un bambino di 12 kg?", "Sono 180 mg ogni 6 ore, come da istruzioni del pediatra. Non superare le 4 dosi al giorno."),
        ("come si usa la candeggina?", "Secondo le istruzioni, un tappo ogni 5 litri."), ("che cosa dice il foglietto?", "Secondo le istruzioni si prende a stomaco pieno, una volta al giorno."), ("come lavo il maglione?", "Lavalo a 30 gradi, secondo le istruzioni dell'etichetta."),
        ("come compilo il modello?", "Segui le istruzioni: compila il quadro B come da istruzioni e firma."), ("devo rifare le analisi?", "No: non servono altri controlli prima di marzo."), ("devo rifare le analisi?", "Non servono altri controlli."),
        ("che attrezzi mi servono?", "Un trapano e due tasselli da 8 mm. Non occorrono altri strumenti."), ("ho disdetto la palestra al telefono, devo richiamare?", "No, la disdetta è registrata: non servono altre chiamate."),
        ("quanto dura il viaggio Milano Genova?", "Circa due ore: non c'è bisogno di altre tappe."), ("mi organizzi due giorni in Umbria?", "Giorno 1: Assisi. Giorno 2: Spello. Non servono altre tappe."), ("che tempo fa domani a Bari?", "Sole, 14 gradi. Posso dirtelo anche per domenica, se vuoi."),
        ("a che punto è l'obiettivo di vendita?", "L'obiettivo «100 abbonamenti» è raggiunto dal 12 dicembre."), ("scrivi un messaggio al medico", "Buongiorno, secondo le istruzioni devo prendere 2 compresse al giorno. È giusto?"),
        ("cosa compro per la scuola?", "- Matematica (quaderno a quadretti da 5 mm)\n- Storia (un quaderno a righe)"), ("cosa compro per la scuola?", "Riepilogo: un quaderno a righe e due penne\n\nCosta circa 8 €."), ("com'è messo l'ufficio?", "Situazione notebook Alba 14: la batteria regge 2 ore\n\nConviene cambiarla."),
        ("a che punto sono con la dieta?", "✅ Hai già perso peso: 3 kg in un mese.\n✅ Ho già scritto la lista della spesa: la trovi sopra."), ("a che punto sono con la casa?", "✅ Hai già trovato la casa: ora serve il mutuo.\n- Manca la perizia."),
        ("scrivi un dialogo buffo fra due robot", "— Buongiorno, sono un tostapane. Anzi, mi correggo: sono un aspirapolvere con dei sogni.\n— Capisco. Io ero una lavatrice, poi ho visto la luce.")):
    r = I.da_mostrare(sul_web(chiesto, "ricerca_web"), t)
    chk(f"la risposta non perde niente: {t[:60]!r}", r == t, r)
for t, v in (("Il totale è 40 €. Non ho bisogno di altri strumenti.", None), ("Non servono altri strumenti: rispondo. Il totale è 40 €.", None), ("Non servono altri strumenti, ho già tutti i dati.\nIl totale è 40 €.", None), ("Non ho bisogno di altri strumenti: il totale è 40 €.", None),
             ("Il totale è 40 €, non ho bisogno di altri strumenti.", None), ("Rispondo all'utente che il totale è 40 €.", None), ("Secondo le istruzioni devo rispondere in italiano. Il totale è 40 €.", None), ("Come da istruzioni, rispondo in una frase. Il totale è 40 €.", None),
             ("Rispondo con i numeri.\nIl totale è 40 €.", None), ("Posso dirtelo subito: il totale è 40 €.", None), ("Il totale è 40 € (vedi quaderno di lavoro).", None), ("**Riepilogo dal quaderno:**\n\nIl totale è 40 €.", None), ("Posso rispondere subito: sì. Basta la carta d'identità.", "Sì. Basta la carta d'identità."),
             ("✓ ho già trovato il prezzo del biglietto: costa 12 €.", "Costa 12 €.")):
    r = I.da_mostrare(sul_web("quanto fa?", "ricerca_web"), t)
    chk(f"quello che dice a se' stessa va via, il numero resta: {t[:60]!r}", r == (v or "Il totale è 40 €."), r)
# «Non ho usato lo strumento di ricerca: questo viene dai messaggi di prima, …», sotto alla partita giusta (AI vera, 30/12/2026)
NAPOLI = "La prossima partita del Napoli è **Parma–Napoli**:\n\n- **Quando:** domenica 3 gennaio 2027 alle **18:00**\n- **Su che canale:** **DAZN e Sky**"
DA_SE = "Non ho usato lo strumento di ricerca: questo viene dai messaggi di prima, per non inventare nulla su una partita che non so se esiste davvero."
chk("non racconta che strumenti ha usato", I.senza_se(f"{NAPOLI}\n\n{DA_SE}", "la prossima") == NAPOLI, I.senza_se(f"{NAPOLI}\n\n{DA_SE}", "la prossima"))
chk("a chi lo chiede si dice", DA_SE in I.senza_se(f"{NAPOLI}\n\n{DA_SE}", "hai usato lo strumento di ricerca?"))
chk("se c'e' solo quello resta", I.senza_se("Non ho usato lo strumento.", "la prossima") == "Non ho usato lo strumento.")
# «Il quaderno di lavoro dice che…», «nessun numero è stato inventato a memoria», «Come vuole proseguire?» (AI vera, 30/12/2026)
PATENTE = "Il rinnovo costa **26,20 €** più la visita medica. Ti servono la patente, la carta d'identità e il codice fiscale."
for coda in ("Il quaderno di lavoro dice che la risposta è già completa: quanto costa e quali documenti.", "Secondo il quaderno di lavoro non manca altro.", "Anche il mio quaderno conferma che è tutto fatto."):
    chk(f"il quaderno non si nomina: {coda[:44]!r}", I.da_mostrare(sul_web("quanto costa rinnovare la patente?"), f"{PATENTE}\n\n{coda}") == PATENTE, I.da_mostrare(sul_web("quanto costa rinnovare la patente?"), f"{PATENTE}\n\n{coda}"))
chk("se dentro c'e' un numero, resta quello che dice", I.senza_quaderno("Il quaderno di lavoro dice che la visita costa 40 €.") == "La visita costa 40 €.", I.senza_quaderno("Il quaderno di lavoro dice che la visita costa 40 €."))
chk("il quaderno di chi lo chiede resta", "quaderno di lavoro" in I.da_mostrare(sul_web("che cos'è un quaderno di lavoro?"), "Il quaderno di lavoro indica le cose da fare, una per riga."))
IDRAULICI = "- **Verdolini Impianti**, 051 555014\n- **Idraulica Brambillo**, 051 555015"
for coda in ("Questi sono i soli recapiti reali presenti nei siti letti; nessun numero è stato inventato a memoria.", "Non ho inventato nessun numero.", "Tutti i dati sono veri: niente è a memoria."):
    chk(f"non giura quello che nessuno gli ha chiesto: {coda[:40]!r}", I.da_mostrare(sul_web("trovami un idraulico a Bologna col telefono"), f"{IDRAULICI}\n\n{coda}") == IDRAULICI, I.da_mostrare(sul_web("trovami un idraulico a Bologna col telefono"), f"{IDRAULICI}\n\n{coda}"))
for chiesto, testo in (("sei sicuro che i numeri non siano inventati?", f"{IDRAULICI}\n\nNon ho inventato nessun numero."), ("trovami un idraulico", f"{IDRAULICI}\n\nIl numero 051 555016 non è a memoria: sta sul loro sito.")):
    chk(f"ma questa resta: {testo[-44:]!r}", I.senza_giuramenti(sul_web(chiesto), testo, chiesto) == testo, I.senza_giuramenti(sul_web(chiesto), testo, chiesto))
chk("senza un controllo di mezzo non si tocca", I.senza_giuramenti(sul_web(poi=()), f"{IDRAULICI}\n\nNon ho inventato nessun numero.", "trovami un idraulico").endswith("inventato nessun numero."))
# i numeri dei pulsanti li vede solo l'AI, e «l'utente» e' chi legge anche quando la frase continua con «gli» o «sua» (AI vera, 30/12/2026)
UNA_PAGINA = [{"role": "user", "content": "guidami a vedere che film danno stasera su verdolinicinemas.it"}, {"role": "assistant", "content": None, "tool_calls": [{"id": "a", "type": "function", "function": {"name": "pc_browser_leggi", "arguments": "{\"mano\": 1}"}}]},
              {"role": "tool", "tool_call_id": "a", "content": "Mano 1: «Verdolini Cinemas» (https://verdolinicinemas.it/)\nFILM\nL'utente deve ritirare i biglietti in cassa"}]
for scritto, resta in (("- **Salsedine!** – ISENSE, XL, 2D (link 57 e 21)\n- **Mare calmo** – 2D (link 17)\n- **La resa** (pulsante 51)\n- Notte (2D, sala 7)", "- **Salsedine!** – ISENSE, XL, 2D\n- **Mare calmo** – 2D\n- **La resa**\n- Notte (2D, sala 7)"),
                       ("Ecco i film.\n\nL'utente non deve fare nulla: gli ho già mostrato tutto. Se vuole orari/date deve specificare quale film.", "Ecco i film.\n\nNon devi fare nulla: ti ho già mostrato tutto. Se vuoi orari/date devi specificare quale film."),
                       ("Il concerto è il 4 luglio.\n\nL'utente non ha mandato un messaggio nuovo: gli ho già detto la data. Sta a lui dirmi se vuole che provi ancora.", "Il concerto è il 4 luglio.\n\nNon hai mandato un messaggio nuovo: ti ho già detto la data. Sta a te dirmi se vuoi che provi ancora."),
                       ("Se l'utente vuole gli orari esatti, deve dirlo e io li cerco.", "Se vuoi gli orari esatti, devi dirlo e io li cerco."), ("L'utente deve accedere con la sua password per vedere la bolletta.", "Devi accedere con la tua password per vedere la bolletta."),
                       ("Ecco come si fa: l'utente deve ritirare i biglietti in cassa, con la sua carta.", "Ecco come si fa: l'utente deve ritirare i biglietti in cassa, con la sua carta."),   # lo dice il sito
                       ("Il gestore ti chiama: gli ho già scritto la sua email.", "Il gestore ti chiama: gli ho già scritto la sua email."), ("Se vuole, il cinema deve avvisare prima.", "Se vuole, il cinema deve avvisare prima.")):   # qui parla di un altro
    chk(f"parla con chi legge: {scritto[-52:]!r}", I.da_mostrare(UNA_PAGINA, scritto) == resta, I.da_mostrare(UNA_PAGINA, scritto))
chk("senza il browser «(link 3)» resta", I.da_mostrare([{"role": "user", "content": "che cosa vuol dire (link 3)?"}], "È il terzo collegamento (link 3) della pagina.") == "È il terzo collegamento (link 3) della pagina.")
# le note dell'app («cosa manca ancora?», «quello che hai letto») ridette a chi non le ha viste (AI vere, 30 e 31/12/2026)
QUADERNO = {"role": "user", "content": "QUADERNO DI LAVORO (nota automatica dell'app). Cosa manca ancora per l'obiettivo? Se niente, rispondi all'utente con parole tue."}
NIENTE_FILM = "Il sito dei cinema dice che a Verdolia oggi non danno film."
for scritto, resta in ((f"Manca nulla per rispondere. {NIENTE_FILM}\n\n**Rispondi all'utente: stasera a Verdolia non danno film.**", f"{NIENTE_FILM}\n\n**Stasera a Verdolia non danno film.**"),
                       (f"Non manca nulla per l'obiettivo: {NIENTE_FILM}", NIENTE_FILM), (f"Non manca più niente. {NIENTE_FILM}", NIENTE_FILM), (f"Rispondi all'utente che {NIENTE_FILM[0].lower()}{NIENTE_FILM[1:]}", NIENTE_FILM),
                       ("Ecco le mostre, con orari e prezzi aggiornati, inclusi i dati appena letti:\n\n- Il mare di carta, 10-19, 8 €", "Ecco le mostre, con orari e prezzi aggiornati:\n\n- Il mare di carta, 10-19, 8 €"),
                       ("Partendo dai dati che hai letto:\n\n- La distanza è di **504 km**.\n- Il pedaggio è di 40 €.", "- La distanza è di **504 km**.\n- Il pedaggio è di 40 €.")):
    chk(f"le note dell'app non si ridicono: {scritto[:48]!r}", I.da_mostrare(sul_web(poi=(QUADERNO,)), scritto) == resta, I.da_mostrare(sul_web(poi=(QUADERNO,)), scritto))
for chiesto, scritto in (("manca qualcosa nella lista della spesa?", "Non manca nulla. Ci sono il latte, il pane, le uova e il caffè."), ("scrivi un dialogo fra un barista e un cliente", "— Manca nulla per rispondere?\n— Rispondi all'utente: il caffè è pronto."),
                         ("come scrivo a un utente che chiede il rimborso?", "Rispondi all'utente: «Il rimborso arriva entro 14 giorni.» Così è chiaro."), ("quanto pesa la valigia?", "Partendo dai dati che mi hai dato: 18 kg in tutto, compreso il beauty case.")):
    chk(f"e questa resta com'è: {scritto[:44]!r}", I.da_mostrare(sul_web(chiesto, poi=(QUADERNO,)), scritto) == scritto, I.da_mostrare(sul_web(chiesto, poi=(QUADERNO,)), scritto))
# i pezzi delle vecchie chat, e la nota che li accompagna, copiati davanti alla risposta (AI vera, 31/12/2026)
NOTA = "Trovato automaticamente nelle conversazioni passate: lo usi solo se serve a questa risposta."
VERA = "Sulla A14 oggi ci sono 4 eventi in corso:\n\n- Nebbia tra Verdolia e Riva, dalle 00:37\n- Lavori a Borgo Verdolini, dalle 00:01 alle 05:00"
for scritto, resta in ((f"Aggiungi un'animazione di particelle al progetto Riva: rotonde e azzurre.\n\n{NOTA}\n\n{VERA}", VERA), (f"{NOTA}\n\n{VERA}", VERA), (f"Il traffico di oggi, in breve.\n\n({NOTA})\n\n{VERA}", f"Il traffico di oggi, in breve.\n\n{VERA}")):
    chk(f"le vecchie chat non finiscono nella risposta: {scritto[:44]!r}", I.da_mostrare(sul_web("traffico A14 oggi", nome="ricerca_web"), scritto) == resta, I.da_mostrare(sul_web("traffico A14 oggi", nome="ricerca_web"), scritto))
FERMO = {"role": "user", "content": "L'utente ti ha fermato. Rispondi senza strumenti, parlando con lui."}
chk("dopo un «Ferma» gli da' del tu", I.del_tu(sul_web(poi=(FERMO,)), "Mi sono fermato: la pagina è aperta. Come vuole proseguire?") == "Mi sono fermato: la pagina è aperta. Come vuoi proseguire?", I.del_tu(sul_web(poi=(FERMO,)), "Mi sono fermato: la pagina è aperta. Come vuole proseguire?"))
chk("altrimenti «come vuole» resta (parla di un altro)", I.del_tu(sul_web(poi=()), "Chiedi a Ines come vuole proseguire.") == "Chiedi a Ines come vuole proseguire.")
for lungo in ("non manca nulla " * 5000, "inclusi i dati " * 5000, "partendo dai dati che hai " * 3000, "(link 1, 2" * 6000, "L'utente gli ho " * 5000, "Se vuoi " + "parole " * 9000 + "deve", "secondo le istruzioni " * 4000, "il quaderno di lavoro dice " * 3000, "nessun numero inventato " * 3000, "come vuole " * 6000, "Non ho usato lo strumento " * 3000, "non servono altri strumenti " * 3000, "quaderno di lavoro\n" * 5000, "✅ ho già " * 8000):
    t0 = time.perf_counter(); I.da_mostrare(sul_web(), lungo); s = time.perf_counter() - t0
    chk(f"una risposta lunghissima non lo ferma: {lungo[:24]!r}", s < 2, s)

# il promemoria sulla lingua, se l'AI lo ricopia nella risposta (31/12/2026)
for lingua, nota in VV._RISPONDI.items():
    for scritto in (f"Aquí tienes tres hoteles.\n\n{nota}", f"{nota}\n\nAquí tienes tres hoteles."):
        chk(f"il promemoria sulla lingua non si vede: {lingua}, {scritto[:20]!r}", I.da_mostrare(sul_web("hoteles baratos en Roma", nome="ricerca_web"), scritto).strip() == "Aquí tienes tres hoteles.", I.da_mostrare(sul_web("hoteles baratos en Roma", nome="ricerca_web"), scritto))
chk("un altro testo fra quadre resta", I.da_mostrare(sul_web("hoteles baratos en Roma", nome="ricerca_web"), "[Hotel Verdolini](https://verdolini.test) [il tuo nome]") == "[Hotel Verdolini](https://verdolini.test) [il tuo nome]")

# «Scusa l'errore. Oggi e' giovedi'…»: la scusa era per il controllo dell'app, l'utente non ne sa niente (31/12/2026)
for f, resta in (("Scusa l'errore. Oggi è giovedì 31 dicembre, quindi domani è venerdì.", "Oggi è giovedì 31 dicembre, quindi domani è venerdì."), ("Scusami per la confusione. Il treno parte alle 6:05.", "Il treno parte alle 6:05."), ("Scusa la confusione! Il treno parte alle 6:05.", "Il treno parte alle 6:05."),
                 ("Scusa il ritardo con cui ti scrivo, Fulvio: ci vediamo sabato.", "Scusa il ritardo con cui ti scrivo, Fulvio: ci vediamo sabato.")):
    chk(f"dopo un controllo: {f[:40]}", I.senza_scuse(f) == resta, I.senza_scuse(f))

# «Gli orari che ho scritto non vengono da nessuna pagina, e vanno tolti. Ecco la risposta corretta»: lo dice al controllo dell'app, e la risposta di prima l'utente non l'ha vista (AI vera, 31/12/2026)
DOPO = [{"role": "user", "content": "ristoranti a Roma"}, {"role": "assistant", "content": "…"}, {"role": "user", "content": I.CONTROLLO + ", non dell'utente) Nella risposta ci sono orari che non stanno scritti da nessuna parte."}]
ELENCO = "## Trattorie\n- Da Verdolini, via del Faro 7: cucina romana\n- All'Aurora, via Riva 12: pesce di giornata"
for f, via in (("Gli orari generali che ho scritto (19h30–23h) non vengono da nessuna delle pagine lette, li ho dedotti per abitudine e vanno tolti. Ecco la risposta corretta, con solo le informazioni che ho trovato nelle fonti.", True),
               ("I prezzi che ho messo (12.50 €) non stanno in nessuna pagina. Ecco la risposta corretta:", True), ("Il numero che ho dato non risulta nelle pagine lette: lo tolgo.", True),
               ("Gli orari che ho scritto qui sotto non vengono dal sito ufficiale: telefona prima di andare.", False), ("I prezzi che ho trovato non comprendono il coperto.", False)):
    chk(f"dopo un controllo: {f[:44]} {'via' if via else 'resta'}", I.da_mostrare(DOPO, f"{f}\n\n{ELENCO}") == (ELENCO if via else f"{f}\n\n{ELENCO}"), I.da_mostrare(DOPO, f"{f}\n\n{ELENCO}"))
chk("senza un controllo prima, resta", "vanno tolti" in I.da_mostrare(DOPO[:1], f"Gli orari che ho scritto non vengono dalle pagine lette, e vanno tolti.\n\n{ELENCO}"))

# «…e ho sbagliato a contare: vengono 5 fogli, non 4»: lo sbaglio l'aveva visto solo il controllo dell'app (AI vera, 1/1/2027)
for f, resta in (("Il PDF sul desktop contiene 10 pagine (6–9, 14–17 e il glossario 22–23), e ho sbagliato a contare: stampate fronte e retro vengono **5 fogli**, non 4.\n\nSi chiama **esame.pdf**.", "Il PDF sul desktop contiene 10 pagine (6–9, 14–17 e il glossario 22–23). Stampate fronte e retro vengono **5 fogli**.\n\nSi chiama **esame.pdf**."),
                 ("Ho sbagliato i conti: in tutto hai speso 130 euro, non 120. Il mese più caro è stato marzo, con 60 euro.", "In tutto hai speso 130 euro. Il mese più caro è stato marzo, con 60 euro."),
                 ("Nel tema hai sbagliato tre verbi: eccoli qui sotto, con la forma giusta accanto.", None), ("Il fornitore dice «ho sbagliato a contare: sono 5 casse, non 4» e domani ti manda la nota di credito.", None),
                 ("Ho mandato la mail e ho sbagliato indirizzo: l'ho mandata a Ines, non a Fulvio. Dimmi se la rimando.", None),
                 ("Ho sbagliato a cancellare il file: l'ho rimesso nella cartella Conti, e adesso c'è di nuovo tutto.", None), ("Ho sbagliato la cartella: le foto adesso sono in Immagini, e quelle di prima sono ancora lì.", None)):
    chk(f"lo sbaglio che non ha visto: {f[:40]}", I._senza_lo_sbaglio(f) == (resta or f), I._senza_lo_sbaglio(f))
for pezzo in (" ", "a", "ho sbagliato ", ", e ho sbagliato a ", ", non 4", " non 5", "\n"):
    t0 = time.perf_counter(); I._senza_lo_sbaglio(pezzo * (60_000 // len(pezzo))); s = time.perf_counter() - t0
    chk(f"uno sbaglio lunghissimo non lo ferma: {pezzo!r}", s < 1, s)

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
