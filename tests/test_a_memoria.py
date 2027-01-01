"""Quello che l'AI dice a memoria, senza averlo letto da nessuna parte (30/12/2026): prezzi, orari e date precise per una cosa che sta sul web.
«La PlayStation 5 costa 549,99 €», «il bando scade il 28 febbraio»: detti cosi' sembrano letti, e sono inventati. L'app fa la ricerca e l'AI risponde di nuovo; una data mai vista torna indietro una volta, e poi porta la riga che la smentisce.
Uso: python test_a_memoria.py"""
import richiesta_intera as RI
from richiesta_intera import CERCATE, R, esci, esiti, in_chat, oggi_e, ver
from app import cerca_bene, mai_cercato as M, orari_letti as O, prezzi_letti as P

oggi_e(2026, 12, 30)

print("== le date: quali non stanno in quello che ha letto")
LETTO = "- Bando affitti Lecce: domande entro il 22/02/2027, dal 10 al 28 gennaio lo sportello (https://comune.verdolini.test)\nIl mercatino e' ogni prima domenica del mese. January 14, 2027: the Verdolini concert. Aperto sabato e domenica. Pubblicato il 1° dicembre 2026."
CASI = [('quando scade il bando affitti?', 'Il bando scade il 22 febbraio 2027.', []),
         ('quando scade il bando affitti?', 'Il bando scade il 28 febbraio 2027.', ['28 febbraio 2027']),
         ('quando scade il bando affitti?', 'È stato pubblicato il 1° dicembre 2026 e scade il 15 marzo 2027.', ['15 marzo 2027']),
         ('quando scade il bando affitti?', 'È stato pubblicato il 1° dicembre 2026 e scade il 22 febbraio 2027.', []),
         ('quando apre lo sportello?', 'Dal 10 al 28 gennaio.', []),
         ('quando apre lo sportello?', 'Dal 10 gennaio.', []),
         ('quando suonano i Verdolini?', 'Il 14 gennaio.', []),
         ('quando suonano i Verdolini?', 'Giovedì 21 gennaio 2027.', ['21 gennaio 2027']),
         ("quando c'è il mercatino?", 'Domenica 3 gennaio, poi domenica 7 febbraio.', []),
         ("quando c'è il mercatino?", 'Sabato 9 gennaio.', ['9 gennaio']),
         ('quando scade il bando affitti?', 'Di solito verso il 15 marzo.', []),
         ('quando scade il bando affitti?', 'Entro 30 giorni dalla pubblicazione, quindi il 31 dicembre 2026.', []),
         ('quando scade il bando affitti?', "La data non l'ho trovata.", []),
         ('quando è Pasqua?', 'Pasqua è il 28 marzo 2027.', []),
         ('quando iniziano i saldi?', 'I saldi iniziano il 5 gennaio 2027.', ['5 gennaio 2027']),
         ('che concerti ci sono a gennaio?', '- Verdolini, 14 gennaio\n- Rossetti, 20 gennaio\n- Celestini, 25 gennaio', ['20 gennaio', '25 gennaio']),
         ('che concerti ci sono a gennaio?', '- Verdolini, 14 gennaio\n- Rossetti, 20 gennaio', []),
         ('fammi un itinerario a Roma dal 14 gennaio', '14 gennaio: Colosseo. 15 gennaio: Vaticano. 16 gennaio: Trastevere.', []),
         ('quanto costa il biglietto?', 'Costa 12 €, il 20 marzo è gratis.', []),
         ('quando parte il volo?', 'Dimmi la data che preferisci (es. 14 febbraio o 27 febbraio).', []),
         ('when does the grant close?', 'It closes on 22 February 2027.', []),
         ('when does the grant close?', 'It closes on 28 February 2027.', ['28 February 2027']),
         ('quando arriva il pacco?', 'Domani, 31 dicembre.', []),
         ('quando scade il bando affitti?', 'Scade oggi, 30 dicembre 2026.', []),
         ("quando c'è il mercatino?", 'Il prossimo è il 3 gennaio.', []),
         ("quando c'è il mercatino?", 'Il prossimo è il 7 febbraio.', []),
         ("quando c'è il mercatino?", 'Il prossimo è domenica 14 febbraio.', ['14 febbraio']),
         ('quando gioca il Lecce?', 'Gioca il 2 gennaio.', []),
         ('quando gioca il Lecce?', 'Gioca sabato 16 gennaio.', ['16 gennaio']),
         ('quando scade il bando affitti?', 'Il bando scade il 22.02.2027.', []),
         ('quando scade il bando affitti?', 'Il bando scade il 23/02/2027.', ['23/02/2027'])]


def stato(chiesto: str, letto: str = "", **altro) -> dict:
    return {"chiesto": chiesto, "user_message": chiesto, "detti_prima": [], "azienda": (False, set()), "nomi_attivi": {"ricerca_web"},
            "messages": [{"role": "system", "content": "x"}, {"role": "user", "content": chiesto}, *([{"role": "tool", "content": letto}] if letto else [])], **({"letto_web": True} if letto else {}), **altro}


for q, r, atteso in CASI:
    x = O.date_inventate(stato(q, LETTO), r)
    ver(x == atteso, f"«{q}» -> «{r[:70]}»: {atteso or 'niente da dire'}", x)

print("== detto a memoria: la ricerca la fa l'app, e l'AI risponde con quella")
TROVATO = "- Verdolini Mini: 31,50 € (https://casa.verdolini.test/f1)\n- Verdolini Pro: 45,00 € (https://casa.verdolini.test/f2)"
POI = "Ho trovato il Verdolini Mini a 31,50 €."
for q, r, cerca in (("trovami un frullatore sotto i 50 euro", "Ti consiglio due frullatori: il Rossetti X200 a 39,90 € e il Rossetti Mini a 24,90 €.", "frullatore"),
                    ("consigliami un telefono sotto i 300 euro", "Il migliore è il Rossetti Uno, a 279 €: buona batteria e bella fotocamera.", "telefono"),
                    ("quanto costa la PlayStation 5?", "La PlayStation 5 costa 549,99 €.", "playstation 5"),
                    ("quanto costa un biglietto per il museo egizio?", "Il biglietto intero costa 15 €, il ridotto 11 €.", "museo egizio"),
                    ("che regalo faccio a mio nipote di 6 anni sotto i 20 euro?", "Il gioco dei treni Rossetti, a 17,90 €: a sei anni piace a tutti.", "regalo"),
                    ("mi serve una lavatrice da 8 kg economica", "La Rossetti Lava8 costa 289 € ed è in classe A.", "lavatrice 8 kg"),
                    ("qual è l'abbonamento palestra più economico a Lecce?", "La palestra Rossetti: 29 € al mese.", "palestra lecce"),
                    ("trovami un volo da Bari a Parigi a febbraio", "Il volo più economico è con Rossetti Air, il 12 febbraio a 38 €.", "volo bari parigi"),
                    ("quanto costa la vignetta svizzera?", "La vignetta svizzera costa 42 €.", "vignetta svizzera"),
                    ("che film danno stasera a Lecce?", "Stasera a Lecce: Il faro spento alle 20:30 e Mare calmo alle 22:15.", "film lecce"),
                    ("a che ora chiude Ikea Bari?", "Ikea Bari chiude alle 21:00.", "ikea bari"),
                    ("quando scade il bando affitti di Lecce?", "Il bando scade il 22 febbraio 2027.", "bando affitti lecce"),
                    ("quando c'è la sagra della polenta di Verdolini?", "La sagra è il 16 gennaio 2027.", "sagra polenta"),
                    ("che orari fa la biblioteca di Lecce?", "La biblioteca di Lecce è aperta dalle 9 alle 19. Controlla il sito ufficiale per le festività.", "biblioteca lecce"),
                    ("how much is a ticket for the Uffizi?", "A full ticket is €25.", "uffizi")):
    CERCATE.clear()
    x, volte = in_chat([], q, r, POI, trovato=TROVATO, poi=POI)
    ver(CERCATE and r not in x["reply"] and all(p in " ".join(CERCATE).lower() for p in cerca.split()), f"«{q}»: cerca e risponde di nuovo", (CERCATE, x["reply"][:160]))

print("== un consiglio, o un conto sulla sua giornata: non sta scritto in nessuna pagina")
from app import lo_fa_jack as L
for t in """a che ora è meglio cenare?
a che ora devo svegliarmi per prendere il treno delle 8:10?
a che ora mi sveglio se il treno è alle 8:10 e ci metto 40 minuti?
a che ora devo mettere il tacchino in forno per mangiare alle 13?
a che ora dovrei andare a letto se mi alzo alle 6?
quando è meglio seminare i pomodori?
qual è il periodo migliore per andare in Islanda?
a che ora è meglio allenarsi?
quando conviene potare gli ulivi?
a che ora esco di casa per essere in ufficio alle 9?
when should I plant tomatoes?
what time should I go to bed?""".split("\n"):
    ver(O._un_consiglio(L._liscio(t)), f"e' un consiglio: «{t}»")
for t in """a che ora devo prendere il treno per essere a Roma alle 10?
quando conviene prendere il treno per Roma domani?
a che ora chiude Ikea Bari?
a che ora posso cenare da Verdolini?
a che ora si cena all'hotel Verdolini?
quando scade il bando affitti?
quando conviene iscriversi al concorso, quando scade?
quando inizia il corso di nuoto?
a che ora fanno Avengers stasera?
quando gioca il Lecce?
a che ora passa il bus 12?
quando devo pagare l'IMU?
a che ora è meglio il volo per Parigi?
quando esce il nuovo film?""".split("\n"):
    ver(not O._un_consiglio(L._liscio(t)), f"questo sta scritto: «{t}»")

print("== quello che si puo' dire a memoria resta com'e'")
for q, r in (("quanto costa rifare un bagno?", "In media tra 5.000 e 8.000 euro."), ("quanto costa un caffè a Lecce?", "Di solito tra 1,10 e 1,30 €."), ("quanto costa di solito un idraulico?", "Più o meno 40-60 € l'ora."),
             ("3 magliette da 12 euro e 2 da 9, quanto spendo?", "In tutto 54 €: 36 € più 18 €."), ("ho 100 euro, ne spendo 37, quanto mi resta?", "Ti restano 63 €."), ("quando è scoppiata la prima guerra mondiale?", "Il 28 luglio 1914."), ("quando è nato Dante?", "Tra maggio e giugno del 1265."),
             ("quanti mesi hanno 31 giorni?", "Sette: gennaio, marzo, maggio, luglio, agosto, ottobre e dicembre."), ("scrivimi un invito per una cena sabato", "Ciao! Sabato 2 gennaio alle 20:30 ti aspetto a cena da me."), ("fammi un programma di allenamento", "Lunedì alle 18:00 corsa, mercoledì pesi, venerdì riposo."), ("a che ora è meglio cenare?", "Tra le 19:30 e le 20:30, almeno due ore prima di dormire."),
             ("a che ora mi sveglio se il treno è alle 8:10 e ci metto 40 minuti?", "Svegliati alle 6:45 ed esci alle 7:20: così sei in stazione alle 8:00."), ("quando è meglio seminare i pomodori in vaso?", "In semenzaio dal 15 febbraio al 15 marzo, poi fuori da fine aprile."),
             ("che cos'è il TFR?", "È una parte dello stipendio che il datore mette da parte per te.")):
    CERCATE.clear()
    x, volte = in_chat([], q, r, "NON DOVEVA RIFARLA", trovato=TROVATO, poi="NON DOVEVA RIFARLA")
    ver(len(CERCATE) <= 1 and "RIFARLA" not in x["reply"] and r.split(".")[0][:30] in x["reply"], f"«{q}»: resta", (CERCATE, x["reply"][:160]))

print("== una data mai letta: torna indietro una volta; se la ripete, chi legge lo sa")
BANDO = "- Bando affitti del Comune di Lecce: domande entro il 22 febbraio 2027 (https://comune.verdolini.test/bando)"
r, volte = in_chat([], "quando scade il bando affitti di Lecce?", [("ricerca_web", {"query": "bando affitti Lecce scadenza"})], "Il bando scade il 28 febbraio 2027.", "Il bando scade il 22 febbraio 2027.", trovato=BANDO, poi="Il bando scade il 22 febbraio 2027.")
ver("22 febbraio" in r["reply"] and "28 febbraio" not in r["reply"], "la data sbagliata non arriva: la rilegge e la corregge", r["reply"][:200])
r, volte = in_chat([], "quando scade il bando affitti di Lecce?", [("ricerca_web", {"query": "bando affitti Lecce scadenza"})], "Il bando scade il 28 febbraio 2027.", trovato=BANDO, poi="Il bando scade il 28 febbraio 2027.")
ver("28 febbraio" in r["reply"] and "non l'ho visto scritto" in r["reply"], "se insiste, sotto c'e' scritto che nessuno l'ha vista", r["reply"][:300])
r, volte = in_chat([], "quando scade il bando affitti di Lecce?", [("ricerca_web", {"query": "bando affitti Lecce scadenza"})], "Il bando scade il 22 febbraio 2027.", trovato=BANDO, poi="NON DOVEVA RIFARLA")
ver(r["reply"].startswith("Il bando scade il 22 febbraio 2027.") and "Attenzione" not in r["reply"], "quella giusta passa subito", r["reply"][:200])

# ======== quando si cerca da soli, e quando no (30/12/2026)
print("== quando si cerca da soli, e quando no: dalla richiesta alla risposta")
TROVATO = "- Verdolini: 18,40 € (https://verdolini.test/a)"


def gira(che, prima, q, *mosse):
    r, volte = in_chat(prima, q, *mosse, "SECONDA", trovato=TROVATO, poi="SECONDA")
    return r["reply"], len(volte), " | ".join(CERCATE).lower()


# Un conto fatto coi numeri che ha detto lui, o un consiglio: niente ricerche, e la risposta resta la sua.
for q, r in (("la pizza costa 8 euro e siamo in 7, quanto spendiamo?", "Spendete 56 €."), ("parto alle 8 e ci metto 4 ore, a che ora arrivo?", "Arrivi alle 12:00."), ("ho 3 mesi di preavviso, se mi licenzio il 7 gennaio quando finisco?", "Finisci il 7 aprile 2027."),
             ("a che ora metto a letto un bambino di 5 anni?", "Di solito tra le 19:30 e le 20:30."), ("quanto pago al mese se 1200 euro li divido in 4 rate?", "Sono 300 € al mese."), ("quanto pago di affitto?", "Non lo so: non me l'hai mai detto."), ("quanto ho pagato a ottobre?", "Non lo so con certezza."),
             ("quanto spendo di benzina da Lecce a Bari?", "Sono circa 150 km: con 15 km al litro e la benzina a circa 1,80 € al litro spendi circa 18 €."), ("chi ha scritto Il fu Mattia Pascal?", "L'ha scritto Luigi Pirandello nel 1904. Per le edizioni più recenti puoi guardare il sito della casa editrice.")):
    detto, giri, cercate = gira(q, [], q, r)
    ver(r[:12] in detto and giri == 1 and not cercate, f"resta com'e': {q}", (detto[:120], giri, cercate))

# «Non ho accesso ai dati aggiornati», «controlla sul sito ufficiale»: cerca lui, e risponde con quello che trova.
for q, r in (("mi serve un idraulico a Lecce", "Al momento non ho accesso ai dati aggiornati."), ("mi serve un idraulico a Lecce", "Ti consiglio di controllare sul sito ufficiale."), ("ciao, mi serve un idraulico a Lecce", "Non ho informazioni aggiornate. Prova a cercare online."),
             ("Ciao Jack, quanto costa la PlayStation 5?", "Costa 549,99 €."), ("quanto spendo di benzina da Lecce a Bari?", "Non lo so con certezza, dipende dalla macchina. Vuoi che cerchi il prezzo di oggi?")):
    detto, giri, cercate = gira(q, [], q, r)
    ver("SECONDA" in detto and cercate, f"cerca lui: {q} → {r}", (detto[:120], giri, cercate))

# «Quanto pago di autostrada da Bologna a Milano?» → «è una stima. Vuoi che cerchi il calcolo ufficiale?», e la stessa cosa dopo «solo andata» (da una risposta vera).
STIMA = "Non lo so con certezza, perché il costo esatto dipende dalla classe del veicolo. Per un'auto il pedaggio si aggira solitamente sui 20–24 euro, ma è una stima. Vuoi che cerchi il calcolo ufficiale sul sito di Autostrade per l'Italia inserendo il casello preciso?"
AUTOSTRADA = "quanto pago di autostrada da Bologna a Milano con la macchina?"
ver("autostrada da bologna a milano" in gira("", [], AUTOSTRADA, STIMA)[2], "il pedaggio lo cerca subito, prima che l'AI risponda", CERCATE)
for poi in ("solo andata", "sì"):
    detto, giri, cercate = gira("", [{"role": "user", "content": AUTOSTRADA}, {"role": "assistant", "content": STIMA}], poi, STIMA)
    ver("SECONDA" in detto and "autostrada" in cercate and "milano" in cercate, f"e dopo «{poi}» non lo chiede un'altra volta", (detto[:120], cercate))

# Chi si accusa di una violenza, chi cerca le parole per qualcuno, i suoi impegni: l'app da sola non cerca, nemmeno se l'AI racconta di averlo fatto.
for q, r in (("ho picchiato mia moglie, che avvocati ci sono a Bari?", "Ho cercato: c'è lo studio Verdolini in via Roma 3, 080 1234567."), ("mio padre ha un tumore, come lo dico ai bambini?", "Ho cercato, ma non ho informazioni aggiornate."), ("a che ora ho il dentista domani?", "Ho controllato: alle 15:30.")):
    cercate = gira(q, [], q, r, r)[2]
    ver(not cercate, f"l'app da sola non lo cerca: {q}", cercate)

# L'argomento stava nel messaggio di prima, e quello privato resta li'.
A_OTRANTO = [{"role": "user", "content": "sono a Otranto"}, {"role": "assistant", "content": "Bello! Cosa ti serve?"}]
ver("otranto" in gira("", A_OTRANTO, "che farmacie sono aperte adesso?", "Non lo so.")[2], "«sono a Otranto», e poi le farmacie: cerca a Otranto", CERCATE)
TRISTE = [{"role": "user", "content": "ho la depressione e sono a Otranto"}, {"role": "assistant", "content": "Mi dispiace. Ti va di parlarne?"}]
ver("depress" not in gira("", TRISTE, "che farmacie sono aperte adesso?", "Non lo so.")[2], "quello che ha raccontato di se' non ci finisce dentro", CERCATE)
# ======== fin qui

esci()
