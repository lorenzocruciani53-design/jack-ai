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
# Promesse trovate rileggendo (29/12/2026): non dicevano nemmeno che cosa facevano, e l'utente restava con quelle.
for t in ("Un attimo e ti dico.", "Un attimo, per favore: controllo.", "Mi informo e torno da te.", "Ricerca in corso…", "Avvio la ricerca delle farmacie di turno.", "Dammi un minuto che controllo.", "Un secondo e ti rispondo.", "One moment, I'm looking it up.", "Hold on, I'm checking.", "Certo! Un momento e ti faccio sapere."):
    ver(O.dice(t, Q) and O.soltanto(dict(SENZA), t), f"e' una promessa anche questa: {t!r}")
# La stessa forma, ma e' la risposta: dipende da che cosa ha chiesto.
for chiesto, t, si in (("quanto ci metti?", "Un minuto.", 0), ("che file sai leggere?", "Leggo PDF, Word e foto.", 0), ("come si dice «I'm reading a book»?", "Leggo un libro.", 0), ("dove prendi i prezzi?", "Li cerco sui siti dei negozi, sul momento.", 0), ("what are the opening hours of the museum?", "Opening hours: 9 am - 6 pm.", 0),
                       ("how long does it take?", "Checking the blades takes five minutes.", 0), ("scrivi la chiusura di una mail in inglese", "Looking forward to hearing from you.", 0), ("che vuol dire «sto cercando»?", "Vuol dire «I'm searching».", 0),
                       ("che vuol dire «gattopardesco»?", "Lo cerco subito.", 1), ("che ore sono a Tokyo?", "Controllo subito.", 1), ("dove danno Dune stasera?", "Cerco sui siti dei cinema.", 1), ("come si traduce «cringe»?", "Un attimo, lo cerco.", 1)):
    s = {**SENZA, "chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}]}
    ver(bool(O.dice(t, chiesto)) == bool(si), f"{'promessa' if si else 'risposta'}: «{chiesto}» «{t}»", O.dove(t, s))
da = time.perf_counter()
O.soltanto(dict(SENZA), "Cerco ora." + "\n" * 60000)
ver(time.perf_counter() - da < .5, "sessantamila a capo in fondo non lo fermano", round(time.perf_counter() - da, 2))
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


for domanda, mosse in ((Q, ("Lo cerco adesso.",)), (Q, ("Un attimo, controllo.", "Va bene, vado a cercare.", "Ok, guardo la pagina.")), (Q, ("Devo fare una ricerca.",)), (Q, ("Ho bisogno di cercare.", "Serve una ricerca aggiornata.")), (Q, (("ricerca_web", {"query": "farmacia di turno Bologna"}), "Ho letto l'elenco. Un attimo, controllo gli orari.")),
                       ("quando apre il museo Verdolini di Lecce?", ("Le aperture le decide il museo. Lo cerco.",))):
    risposta, volte = in_chat(domanda, *mosse)
    ver(risposta.strip().startswith(GIUSTA), f"nella chat normale non finisce con {mosse[-1]!r}", (risposta, len(volte)))
risposta, volte = in_chat("traduci in italiano: I'm looking for it", "Lo cerco.")
ver(risposta.strip() == "Lo cerco." and len(volte) == 1, "la traduzione arriva subito, com'e'", (risposta, len(volte)))
R._pc_dell_utente, R._chiama_con_riserve = _pc, _modello

# ---- «Devo fare una ricerca.», «ho bisogno di cercare.», «serve una ricerca aggiornata.»: dice che cosa ci vuole, e non lo fa (30/12/2026: ventuno modi su trentacinque arrivavano all'utente com'erano)
CI_VUOLE = """Ho bisogno di cercare.
Devo cercare le informazioni.
Ho bisogno di fare una ricerca.
Dovrei cercare sul web.
Devo prima verificare online.
Per risponderti devo cercare sul web.
Per darti un prezzo preciso devo consultare il sito.
Serve una ricerca.
Mi serve cercare.
Mi serve qualche informazione in più dal web.
Devo consultare il web per darti una risposta aggiornata.
Occorre una ricerca aggiornata.
È necessario fare una ricerca.
E' necessaria una ricerca online.
Bisogna cercare online.
Per questo mi serve una ricerca sul web.
Ci vuole una ricerca.
Lasciami cercare.
Lasciami controllare.
Fammi dare un'occhiata.
Fammi controllare.
Permettimi di verificare.
Certo! Devo solo fare una ricerca.
Gli orari cambiano spesso. Devo controllare.
Dovrò cercare online.
Ho bisogno di informazioni aggiornate dal web.
Servono dati aggiornati dal web.
Let me search.
I need to look this up.
I'd have to look that up.
This needs a web search.
I should check online.
Necesito buscar esta información.
Tengo que consultarlo.
Je dois faire une recherche.
J'ai besoin de vérifier.
Ich muss das nachschlagen.
Ich muss erst im Internet suchen.
Preciso pesquisar.
Tenho de verificar.""".splitlines()
passano = [f for f in CI_VUOLE if O.dice(f, "che spiagge per cani ci sono a Rimini?") is None]
ver(not passano, f"{len(CI_VUOLE)} modi di dire che deve cercare, e nessuno passa per una risposta", passano)
# E le risposte vere che ci somigliano restano dove sono.
CI_SOMIGLIA = [("che serve per vendere casa?", "Serve una verifica catastale."), ("che serve per vendere casa?", "Serve la planimetria e il certificato energetico."), ("ogni quanto si controlla l'olio?", "Bisogna controllare l'olio ogni 5.000 km."),
      ("che fa la polizia locale?", "Controlla il traffico e la sosta."), ("cosa devo fare prima di partire?", "Devi controllare le gomme e l'olio."), ("che significa SEO?", "È il lavoro che serve per farsi trovare nei motori di ricerca."),
      ("come si scrive una tesi?", "Occorre una domanda chiara, e una ricerca bibliografica fatta bene."), ("cosa serve per una tesi di dottorato?", "Serve un progetto di ricerca."), ("che cosa serve per brevettare un'idea?", "È necessaria una ricerca di anteriorità, che costa circa 300 euro."),
      ("mi scrivi un messaggio al mio capo?", "Ciao, devo controllare gli orari."), ("come si dice «devo cercare» in inglese?", "I need to search."), ("traduci in inglese: devo verificare online", "I need to check online."), ("che film danno a Lecce?", "Di che cinema? Dimmi quale e lo cerco."),
      ("che serve a un ricercatore?", "Servono fondi per la ricerca."), ("che cosa ti serve per aiutarmi?", "Mi serve il modello del telefono."), ("cosa ti serve?", "Mi servono la città e il giorno."), ("a che serve il telescopio?", "Serve a guardare le stelle."), ("chi può guidare?", "Bisogna avere la patente."),
      ("quanto dura la batteria?", "Dura sei ore. Per farla durare di più conviene abbassare la luminosità."), ("che devo fare per il passaporto?", "Devi prenotare online e andare in questura."), ("dove si cerca un lavoro?", "Bisogna guardare gli annunci, e andare al centro per l'impiego."),
      ("come faccio a sapere se è vero?", "Bisogna controllare la fonte."), ("che dice il medico?", "Dice che devo fare un controllo tra sei mesi."), ("che cosa devo leggere per l'esame?", "Leggi i primi tre capitoli."), ("il gatto ha fame?", "Forse: prova a dargli da mangiare."), ("quando apre la mostra?", "Apre il 3 marzo. Conviene prenotare online."),
      ("devo rinnovare la carta d'identità, che serve?", "Serve una foto recente e la vecchia carta."), ("come si apre un barattolo?", "Serve una presa salda: prova con un guanto di gomma."), ("cosa vuol dire due diligence?", "È la verifica che si fa prima di comprare un'azienda.")]
prese = [(q, f) for q, f in CI_SOMIGLIA if O.dice(f, q) is not None]
ver(not prese, f"{len(CI_SOMIGLIA)} risposte vere che ci somigliano, e nessuna presa per una promessa", prese)
for nome, testo in (("a capo", "Devo" + "\n" * 60000), ("spazi", "ho" + " " * 90000 + "bisogno di cercare."), ("ripete", "devo controllare " * 5000), ("lettere", "per" + "a" * 90000), ("per", "per risponderti " * 6000), ("trattini", "— " * 40000 + "devo cercare.")):
    ora = time.perf_counter()
    O.dice(testo, "x")
    ver(time.perf_counter() - ora < 1, f"testo enorme ({nome}): {time.perf_counter() - ora:.2f} s")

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
# ======== quando si cerca da soli, e quando no (30/12/2026)
# «Vediamo un po' cosa c'è in giro.», «Ci penso io!», «Sure, I'm on it!»: anche queste promettono, e non e' successo niente. (la richiesta, la risposta)
def sola(chiesto):
    return {**SENZA, "chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}]}


BB, HOTEL, FERMO = "trovami un b&b a Matera", "find me a cheap hotel in Rome", """Vediamo un po' cosa c'è in giro.|Vediamo cosa trovo.|Certo! Vediamo che cosa offre la zona.|Ci penso io!|Va bene, ci penso subito io.|Me ne occupo io.|Lascia fare a me.|Mi metto subito all'opera.|Mi metto alla ricerca!|Provvedo subito.|Mi attivo subito! Un attimo."""
for q, r in (*((BB, r) for r in FERMO.split("|")), *((HOTEL, r) for r in ("Sure, I'm on it!", "On it!", "Let's see what's out there.", "Right away!", "I'll get right on it.")),
             ("búscame un hotel barato en Roma", "¡Claro! Me pongo a ello."), ("trouve un hôtel pas cher à Rome", "Je m'en occupe."), ("such mir ein Hotel in Rom", "Ich kümmere mich darum.")):
    ver(O.soltanto(sola(q), r), f"promette e basta: {q} -> {r}")
for q, r in ((BB, "Vediamo cosa c'è in giro: il B&B Verdolini costa 60 € e sta in centro."), (BB, "Vediamo un po' cosa c'è in giro:\n- B&B Verdolini\n- B&B Aurora"), ("traduci in italiano: I'm on it", "Ci penso io."), ("come si dice «ci penso io» in inglese?", "I'm on it."),
             ("scrivimi un messaggio per il capo: la relazione la faccio io", "Me ne occupo io, la consegno venerdì."), ("che cosa vuol dire on it?", "Significa «ci sto lavorando»."), ("cosa c'è da vedere a Matera?", "I Sassi, la cattedrale e la cripta."), ("how do I turn it on?", "Press the button on it.")):
    ver(not O.soltanto(sola(q), r), f"e' una risposta: {q} -> {r[:60]}")
# ======== fin qui


esci()
