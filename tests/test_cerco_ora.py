"""«Cerco ora.», e poi niente (app/cerco_ora.py, 28/12/2026): quello che Jack dice di fare lo deve fare. E «ieri sera» coi film di stasera. Senza AI, senza rete."""
from richiesta_intera import R, FATTI, Sito, esci, jack, ver  # noqa: E402  (vuota le chiavi: va per primo)

import time

from app import cerco_ora as O, giorno_giusto as G, verita as V  # noqa: E402

Q = "che farmacia di turno c'è stanotte a Bologna?"
PROMESSE = ("Non ho ancora i dati di stasera: le farmacie di turno le comunica Federfarma, giorno per giorno. Cerco ora.", "Cerco ora.", "Lo cerco adesso.", "Un attimo, controllo.", "Un momento, cerco le farmacie di turno a Bologna.", "Vado a vedere sul sito della Asl.",
            "Adesso guardo e ti dico.", "Faccio una ricerca.", "Sto cercando le farmacie di turno...", "Dammi un secondo, cerco.", "Ti trovo subito la farmacia.", "Apro il sito e guardo.", "Ok, cerco le farmacie di turno a Bologna per stanotte.", "Va bene, vado a cercare.",
            "Certo! Cerco subito le informazioni per te.", "Procedo con la ricerca.", "Let me search for that.", "I'll look it up now.", "Per rispondere mi serviva l'elenco aggiornato. Lo cerco.", "Consulto il sito di Federfarma.", "Ecco, apro la pagina delle farmacie di turno.",
            "Cerco le farmacie di turno a Bologna. Ti aggiorno appena ho i risultati.", "**Cerco subito.**", "Do un'occhiata al sito.", "Faccio subito una ricerca sul web.", "Sto controllando gli orari… un attimo.", "Cercherò le farmacie di turno.", "Ok! Un attimo che guardo.",
            "Voy a buscar la farmacia de guardia.", "Je vais chercher la pharmacie de garde.", "Ich suche jetzt die Notdienst-Apotheke.", "Vou procurar a farmácia de serviço.", "Searching for pharmacies on duty...", "Sì, controllo gli orari e ti dico.", "Mi metto a cercare.", "Provo a guardare sul sito del Comune.")
RISPOSTE = ("Dimmi la città e cerco subito.", "Vuoi che cerchi le farmacie di turno?", "La farmacia di turno è la Verdolini, via Roma 1, aperta fino alle 8.", "Le fasi sono: 1. Analisi 2. Sviluppo 3. Controllo qualità", "1. Analisi\n2. Sviluppo\n3. Controllo", "Se vuoi, provo con un altro metodo.",
            "Ho cercato e non ho trovato niente.", "Il controllo è gratuito.", "Quando mi dici la zona, cerco le farmacie.", "Per scegliere bene: prezzo, durata, controllo della pressione.", "Ti consiglio di guardare il film.", "Leggi il foglio.", "Controlla la pressione ogni giorno.",
            "La ricerca è finita: niente farmacie aperte.", "Ti trovo bene!", "Ecco la frase: «Cerco casa a Milano.»", "Si dice «Lo cerco».", "Il verbo è «cercare»: io cerco, tu cerchi.", "- Analisi\n- Controllo", "Le parti sono due: ricerca e verifica.", "Il prezzo parte da 13,50 €.", "Procedura: controllo del livello.",
            "Lo stato: controllo della temperatura attivo.", "Mi serve la tua città. Poi cerco.")
for t in PROMESSE:
    ver(O.dice(t), f"e' una promessa: {t[:70]!r}")
for t in RISPOSTE:
    ver(not O.dice(t), f"e' una risposta: {t[:70]!r}", O.dove(t))

SENZA = {"sul_pc": False, "solo_testo": 2, "pc_utente": [], "nomi_attivi": {"ricerca_web", "leggi_pagina_web"}, "chiesto": Q, "user_message": Q, "messages": [{"role": "user", "content": Q}]}
COL_PC = {**SENZA, "pc_utente": [{"acceso": True, "nome": "PC1"}], "luogo_pc": {"pc": "x", "tipo": "sessione"}, "sul_pc": True, "solo_testo": 0, "nomi_attivi": {"ricerca_web", "pc_browser_apri", "pc_browser_clicca", "pc_apri"}}


def rimandata(st, t):   # i due controlli, nell'ordine in cui li fa l'app
    return V._annuncia_e_si_ferma(st, t) or V._promette_e_basta(st, t)


for dove, st in (("nella chat", SENZA), ("sul PC", COL_PC)):
    for t in PROMESSE:
        ver(rimandata(dict(st), t), f"{dove} la si rimanda a farlo: {t[:60]!r}")
        ver(O.soltanto(dict(st), t), f"{dove} non e' una risposta: {t[:60]!r}")
    ver(not O.soltanto(dict(st), "Le farmacie aperte stanotte sono tre:\n- Verdolini, via Roma 1\n- Rossi, via Po 2\n\nControllo anche gli orari."), f"{dove} un elenco vero resta")
# Le parole chieste non sono una promessa.
for chiesto, t in (("traduci in italiano: I'm looking for it", "Lo cerco."), ("scrivimi un annuncio per cercare casa a Milano", "Cerco casa a Milano, massimo 700 euro."), ("scrivi una frase col verbo cercare", "Cerco le chiavi di casa."), ("raccontami una barzelletta", "Il ladro dice: «Permesso?» Apro la porta."),
                   ("correggi: sto cerkando un lavoro", "Sto cercando un lavoro.")):
    st = {**SENZA, "chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}]}
    ver(not O.soltanto(st, t) and not rimandata(st, t), f"sono le parole che ha chiesto: {t!r}")
# L'ultimo messaggio dell'amico, letto nella chat, non l'ha detto Jack.
st = {**COL_PC, "chiesto": "cosa mi ha scritto Verdolini?", "messages": [{"role": "user", "content": "cosa mi ha scritto Verdolini?"}, {"role": "tool", "name": "pc_leggi_schermo", "content": "Verdolini 09:43: Va bene, adesso controllo gli orari e ti dico."}]}
ver(not rimandata(st, "Verdolini ti ha scritto: Va bene, adesso controllo gli orari e ti dico."), "le parole dell'amico non sono una promessa di Jack")
for t in ("cerco " * 5000, "ora " * 5000, "un attimo, " * 3000, "ok, " * 8000, "\n" * 9000, "sto " * 5000, ". " * 9000, "Cerco " + "a" * 20000, "ora, adesso. " * 3000 + "cerco"):
    da = time.perf_counter()
    O.dice(t)
    ver(time.perf_counter() - da < .5, f"non si ferma su un testo enorme: {t[:12]!r}", round(time.perf_counter() - da, 2))

# ---- «ieri sera», coi film di oggi
for chiesto, testo, atteso in (("che film danno stasera a Pescara", "Ieri sera, a Pescara, proiettano:\n- Dune: 21:00", "Stasera, a Pescara, proiettano:\n- Dune: 21:00"), ("che film danno stasera?", "Ecco, ieri sera danno Dune.", "Ecco, stasera danno Dune."),
                               ("chi suona stanotte?", "Ieri notte ci sono i Verdolini.", "Stanotte ci sono i Verdolini."), ("che film danno stasera?", "Ieri sera hanno annullato lo spettacolo: stasera danno Dune.", "Ieri sera hanno annullato lo spettacolo: stasera danno Dune."),
                               ("che film davano ieri sera?", "Ieri sera danno Dune.", "Ieri sera danno Dune."), ("com'è andata la partita?", "Ieri sera ci sono stati tre gol.", "Ieri sera ci sono stati tre gol."), ("stasera piove?", "Stasera piove.", "Stasera piove.")):
    ver(G.stasera(chiesto, testo) == atteso, f"la sera giusta: {testo[:50]!r}", G.stasera(chiesto, testo))

# ---- la chat normale, senza un PC: prima di aver cercato, e dopo
import asyncio  # noqa: E402
import json  # noqa: E402

from app import ricerca_profonda, search  # noqa: E402

TROVATO = "1. Farmacie di turno a Bologna (https://www.farmacieverdolini.test/turni)\nStanotte: Farmacia Verdolini, via Roma 1, aperta tutta la notte."
GIUSTA = "Stanotte è di turno la Farmacia Verdolini, via Roma 1."
_pc, _modello = R._pc_dell_utente, R._chiama_con_riserve
search.web_search = lambda *_a, **_k: TROVATO
if hasattr(R, "_parti_a_cercare"):   # niente rete: le pagine lette sono queste
    async def _trovate(*_a, **_k):
        return TROVATO
    R._parti_a_cercare = lambda *_a, **_k: asyncio.ensure_future(_trovate())
R._pc_dell_utente = lambda u: []


def in_chat(domanda, *mosse):
    coda, volte = list(mosse), []

    async def modello(messages, model, tools=None, **k):
        volte.append(messages[-1])
        m = coda.pop(0) if coda else GIUSTA
        if isinstance(m, str):
            return {"choices": [{"message": {"role": "assistant", "content": m}}]}
        return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{len(volte)}", "type": "function", "function": {"name": m[0], "arguments": json.dumps(m[1])}}]}}]}
    R._chiama_con_riserve = modello

    async def tutto():
        R._EVENTI.set(lambda tipo, dato="": None)
        return await R.chat_completion([], domanda, username="prova_diverso", conv_id_corrente="c1")
    return asyncio.run(tutto())["reply"], volte


for domanda, mosse in ((Q, ("Lo cerco adesso.",)), (Q, ("Un attimo, controllo.", "Va bene, vado a cercare.", "Ok, guardo la pagina.")), (Q, (("ricerca_web", {"query": "farmacia di turno Bologna"}), "Ho letto l'elenco. Un attimo, controllo gli orari.")),
                       ("quando apre il museo Verdolini di Lecce?", ("Le aperture le decide il museo. Lo cerco.",))):
    risposta, volte = in_chat(domanda, *mosse)
    ver(risposta.strip().startswith(GIUSTA), f"nella chat normale non finisce con {mosse[-1]!r}", (risposta, len(volte)))
risposta, volte = in_chat("traduci in italiano: I'm looking for it", "Lo cerco.")
ver(risposta.strip() == "Lo cerco." and len(volte) == 1, "la traduzione arriva subito, com'e'", (risposta, len(volte)))
R._pc_dell_utente, R._chiama_con_riserve = _pc, _modello

# ---- richieste intere: chi promette e si ferma viene rimandato a fare, e una promessa non e' mai l'ultima parola
class Cinema(Sito):
    CASA, TIT, MENU = "https://www.cinemaverdolini.test", "Cinema Verdolini", [("Film", "/film", ""), ("Prezzi", "/prezzi", "")]

    def pagine(self):
        return {"/": ("Cinema Verdolini", self.MENU, ["Benvenuti al Cinema Verdolini", "Tre sale nel centro di Lecce", "Scopri i film in programmazione"]),
                "/film": ("Film in programmazione", self.MENU, ["Film in programmazione oggi", "Il faro", "Orari: 18:30 - 21:00", "La volpe blu", "Orari: 17:15 - 20:45", "Notte a Trieste", "Orari: 22:10"]),
                "/prezzi": ("Prezzi", self.MENU, ["Intero 8 €", "Ridotto 6 €"])}


APRE, FILM = [("pc_browser_apri", {"url": "https://www.cinemaverdolini.test", "mano": 1})], [("pc_browser_clicca", {"numero": 1, "nome": "Film", "mano": 1})]
PRONTA = "Stasera al Cinema Verdolini danno:\n\n- **Il faro**: 18:30 e 21:00\n- **La volpe blu**: 20:45\n- **Notte a Trieste**: 22:10"
for nome, mosse in (("promette, e poi fa", [APRE, "Ho aperto il sito. Un attimo, controllo i film.", FILM, PRONTA]), ("promette subito", ["Lo cerco adesso.", APRE, FILM, PRONTA]), ("promette a ogni passo", [APRE, "Un attimo, controllo.", FILM, "Lo cerco adesso.", PRONTA]),
                    ("non smette di promettere", [APRE, FILM, "Un attimo, controllo.", "Ok, guardo la pagina.", "Lo cerco adesso.", "Va bene, vado a cercare.", PRONTA])):
    r, volte = jack(Cinema(), "guidami a vedere che film danno stasera su cinemaverdolini.test", *mosse)
    testo = str(r["reply"])
    ver("Il faro" in testo and "22:10" in testo and not O.dice(testo), f"richiesta intera, {nome}: arriva l'elenco", (testo, len(volte), FATTI))

esci()
