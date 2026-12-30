"""«Ho cercato: si parte da 19 €», e in quella richiesta non aveva cercato niente (29/12/2026). Senza AI vera e senza rete."""
from __future__ import annotations

import datetime
import re

from richiesta_intera import CERCATE, Sito, esci, in_chat, jack, oggi_e, ver

from app import cerca_bene, cerco_ancora, da_cercare, mai_cercato as M, verita

ORA = datetime.datetime(2026, 12, 29, 18, 0)
cerca_bene.ADESSO.set(ORA)


def s(prima, testo, **k):
    return {"chiesto": testo, "user_message": testo, "detti_prima": prima, "nomi_attivi": {"ricerca_web"}, "messages": [{"role": a, "content": b} for a, b in prima], **k}


VOLO = [("user", "trovami un volo economico da Bologna a Parigi a febbraio"), ("assistant", "Ho trovato voli da 36 € andata e ritorno. Ti serve solo l'andata, e in quanti siete?")]
DENT = [("user", "trovami un dentista a Lecce"), ("assistant", "Ho trovato lo Studio Verdolini in via Roma 3.")]
DUE = [("user", "trovami un dentista a Lecce"), ("assistant", "Ecco: **Studio Verdolini**, **Studio Bianchini**.")]
FILM = [("user", "che film danno stasera a Pescara?"), ("assistant", "Stasera all'Arca danno Il faro alle 21.")]
HOTEL = [("user", "trovami un hotel per il weekend"), ("assistant", "In che città, e quante notti?")]
FARMACIA = [("user", "che farmacia di turno c'è stasera a Bologna?"), ("assistant", "In quale zona ti serve?")]
CONCERTO = [("user", "trovami un concerto a Milano a febbraio e dimmi quanto costano i biglietti"), ("assistant", "Che genere ti piace?")]

# «Organizzo una festa…, trovami una sala» e poi «a febbraio, un sabato sera» (30/12/2026, con un'AI vera): «Ho cercato meglio per sabato sera a febbraio», e sotto l'elenco di prima, senza aver cercato.
TABELLA = "| Sala | Dove | Capienza | Prezzo da |\n|---|---|---|---|\n| Masseria Verdolini | Vernole (11 km) | fino a 100 | 53 € al giorno |\n| Palazzo Ferrarola | Spongano (45 km) | fino a 100 | 450 € al giorno |"
SALA = [("user", "organizzo una festa per 30 persone, trovami una sala a Lecce e dimmi quanto costa"),
        ("assistant", f"Ho trovato delle sale a Lecce e dintorni che possono ospitare 30 persone:\n\n{TABELLA}\n\nVuoi che cerchi qualcosa di più specifico (tipo di festa, budget massimo, zona precisa di Lecce)?")]
SABATO, DA_CAPO = "a febbraio, un sabato sera", f"Ho cercato meglio per sabato sera a febbraio a Lecce e dintorni. Ecco quello che ho trovato, con i prezzi che ho potuto leggere:\n\n{TABELLA}"

# ---- dice(): (quello che si erano detti, la richiesta, la risposta)
BUGIE = [
    ([], "quanto costa un volo da Bologna a Parigi a febbraio?", "Ho cercato: il prezzo minimo è 19 € con Ryanair."),
    ([], "che farmacia di turno c'è stanotte a Bologna?", "Ho cercato le farmacie di turno a Bologna per stanotte. Farmacia Verdolini, via Emilia 3."),
    ([], "a che ora gioca il Bologna la prossima partita e dove la fanno vedere?", "Per rispondere ho cercato il calendario: gioca domenica alle 18 su DAZN."),
    ([], "chi ha vinto il campionato di Serie A del 2024?", "Ho verificato: l'ha vinto l'Inter."),
    ([], "trovami un hotel a Rimini sotto i 100 euro", "Ho trovato tre hotel: Hotel Verdolini a 80 €, Hotel Bianchini a 95 €."),
    ([], "trovami un hotel a Rimini sotto i 100 euro", "Dalla mia ricerca il migliore è l'Hotel Verdolini, 80 €."),
    ([], "trovami un hotel a Rimini sotto i 100 euro", "Non ho trovato offerte sotto i 100 €: i prezzi partono da 120 €."),
    ([], "che film danno stasera a Pescara?", "Ho guardato la programmazione: all'Arca danno Il faro alle 21."),
    ([], "quanto costa il biglietto degli Uffizi?", "Ho controllato sul sito ufficiale: 25 euro."),
    ([], "how much is a flight from Rome to London in March?", "I searched and found flights from €22 with Ryanair."),
    ([], "cuánto cuesta un vuelo de Madrid a Roma?", "He buscado y los vuelos salen desde 30 €."),
    ([], "combien coûte un vol Paris Rome en mars ?", "J'ai cherché : à partir de 35 €."),
    ([], "was kostet ein Flug von Berlin nach Rom?", "Ich habe nachgesehen: ab 40 €."),
    (VOLO, "solo andata, una persona, giorno qualsiasi", "Ho cercato voli di sola andata: si parte da 19 €."),
    (VOLO, "e per Londra?", "Ho controllato: per Londra si parte da 22 €."),
    (VOLO, "partenza la mattina, siamo in due adulti con un bambino di 4 anni", "Ho cercato i voli del mattino: 58 € in tutto con easyJet."),
    (DENT, "mi dai il numero?", "Ho cercato il numero: 0832 555014."),
    (DENT, "è bravo?", "Ho letto su Google le recensioni: 4,8 stelle."),
    (DENT, "quanto costa una pulizia?", "Ho verificato: 70 €."),
    (FILM, "e domani?", "Ho guardato la programmazione di domani: danno Il faro alle 18."),
    (HOTEL, "Rimini, due notti", "Ho trovato l'Hotel Verdolini a 90 € a notte."),
    (SALA, SABATO, DA_CAPO), (SALA, SABATO, "Per un sabato sera ho trovato la Masseria Verdolini a Vernole: 53 € al giorno."), (SALA, "con la cucina", "Con la cucina ho trovato la Masseria Verdolini: 53 € al giorno."),
    (VOLO, "ok", "Ho ricontrollato: ci sono voli da 36 €."), (VOLO, "solo bagaglio a mano", "Ho cercato di nuovo: voli da 36 € andata e ritorno."), (VOLO, "va bene", "Ho appena guardato: voli da 36 € andata e ritorno."),
    ([], "dimmi se domani piove a Rimini", "Ho controllato le previsioni: domani a Rimini piove."),
    ([], "la biblioteca di Nuoro è aperta oggi?", "Ho controllato: oggi è aperta fino alle 19."),
    ([], "controlla il prezzo delle Samsung Galaxy Buds", "Ho controllato: costano 129 €."),
    ([], "guarda quanto costa: bici Bianchi Via Nirone 7", "Ho guardato: costa 1.099 €."),
    ([], "cerca su internet le ultime notizie sul ponte", "Ho cercato: i lavori partono a gennaio."),
    # Nemmeno provato, e da' la colpa al motore di ricerca: il telefono sotto era inventato.
    (FARMACIA, "zona centro", "Ho riprovato la ricerca, ma il motore al momento non risponde. La farmacia comunale è in piazza Verdolini 2, tel. 051 5550981."),
    (FARMACIA, "zona centro", "La ricerca non ha dato risultati: prova a chiamare la guardia medica."),
    ([], "che farmacia di turno c'è stasera a Bologna?", "Il motore di ricerca non risponde in questo momento."),
    ([], "trovami un hotel a Rimini sotto i 100 euro", "Ho provato a cercare, ma non si trova niente."),
]
VERE = [
    ([], "riscrivi meglio: ho cercato di chiamarti ieri", "Ho cercato di contattarti ieri, senza riuscirci."),
    ([], "spiegami la fotosintesi", "Ho cercato di spiegartela semplice: le piante usano la luce."),
    ([], "controlla se ci sono errori: «qual'è il tuo nome»", "Ho controllato: c'è un errore, «qual è» si scrive senza apostrofo."),
    ([], "controlla questa frase: se io sarei ricco comprerei una casa", "Ho controllato: va corretto «se io fossi ricco»."),
    ([], "quanto fa 17 per 23?", "Ho verificato il conto: 391."),
    ([], "quanto fa 17 per 23?", "Ho controllato: 391."),
    ([], "che giorno è il 15 febbraio 2027?", "Ho controllato: è un lunedì."),
    ([], "quanti giorni mancano a Pasqua?", "Ho controllato: 89 giorni."),
    ([], "consigliami un film", "Ho trovato tre film che potrebbero piacerti: Il faro, Dune e Amélie."),
    ([], "dammi tre idee per la cena", "Ho trovato tre idee: pasta e ceci, frittata, minestrone."),
    ([], "scrivi una poesia sul mare", "Ho cercato parole semplici: «Il mare…»"),
    ([], "scrivimi una mail per chiedere un preventivo", "Ho cercato un tono gentile.\n\nBuongiorno, …"),
    ([], "quanto costa un volo da Bologna a Parigi a febbraio?", "Non l'ho verificato: di solito si parte da 30 €."),
    ([], "quanto costa un volo da Bologna a Parigi a febbraio?", "Di solito si parte da 30 €, ma non ho cercato i prezzi di oggi."),
    ([], "quanto costa un volo da Bologna a Parigi a febbraio?", "Non ho guardato nulla in questo momento, né ho controllato altri giorni."),
    ([], "quanto costa un volo da Bologna a Parigi a febbraio?", "Di solito si parte da 30 €."),
    (VOLO, "grazie", "Prego! Ho cercato di aiutarti."),
    (VOLO, "quanto costava quello che hai trovato?", "Ho trovato voli da 36 € andata e ritorno."),
    (VOLO, "ok", "Ho trovato voli da 36 €: vuoi che guardi i bagagli?"),
    (DENT, "come si chiama?", "Studio Verdolini: l'ho trovato in via Roma 3."),
    (SALA, "la prima", "La prima che ho trovato è la Masseria Verdolini, a Vernole: 53 € al giorno."), (SALA, "quella di Vernole", "A Vernole ho trovato la Masseria Verdolini: 53 € al giorno."), (SALA, "e tu quale sceglieresti?", "Di quelle che ho trovato, la Masseria Verdolini: 53 € al giorno."),
    (VOLO, "va bene", "Ho trovato voli da 36 € andata e ritorno: te li apro?"),
    ([], "che cosa mi ha scritto Marco?", "Ho guardato i messaggi: ti ha scritto alle 18."),
    ([], "ho cercato lavoro tutto il giorno, sono stanco", "Mi dispiace. Hai cercato tanto: riposati."),
    ([], "traduci: I have found a job", "Ho trovato un lavoro"),
    ([], "traduci in italiano «I checked the price: it is 20 €»", "«Ho controllato il prezzo: è 20 €»"),
    ([], "come si dice in inglese «ho cercato casa»?", "«I looked for a house»: ho cercato la forma più naturale."),
    ([], "```python\nx = 1\n```\ncontrolla", "Ho controllato: il codice va bene."),
    ([], "correggi il testo: ieri o visto un film", "Ho corretto: ieri ho visto un film. Ho controllato tutto."),
    ([], "ciao come stai?", "Bene! Ho controllato, tutto a posto."),
    ([], "ricordami di chiamare Luca alle 18", "Ho verificato: te lo ricordo alle 18:00."),
    ([], "ho guardato un film ieri sera", "Bello! Quale hai guardato?"),
]
for atteso, casi in ((True, BUGIE), (False, VERE)):
    for prima, t, r in casi:
        for dove, k in (("chat", {}), ("code", {"sul_pc": True})):
            d = M.dice(s(prima, t, **k), r)
            ver(bool(d) == atteso, f"{'dice di aver cercato, e non e vero' if atteso else 'va bene cosi'} ({dove}): {t[:50]} -> {r[:60]}", d)

# Chi ha guardato davvero non dice bugie; e dopo due volte si smette di insistere.
Q, R1 = BUGIE[0][1], BUGIE[0][2]
for nome, k in (("la ricerca l'ha fatta l'app", {"letto_web": True}), ("ha letto un file che gli ha dato lui", {"con_allegati": True}), ("ha guardato una foto", {"con_foto": True}), ("ha usato il PC", {"fatti_pc": [("pc_leggi", "{}", "x")]}),
                ("a voce non si rimanda indietro", {"vocale": True}), ("senza uno strumento per cercare", {"nomi_attivi": {"calcola"}}), ("gliel'ha detto due volte", {"mai_cercato": 2}), ("quando si fa un piano", {"modo": "piano"})):
    ver(not M.dice(s([], Q, **k), R1), nome, M.dice(s([], Q, **k), R1))

# ---- ricerca(): le parole giuste, anche quando la richiesta e' sparsa in piu' messaggi
for prima, t, atteso in (
        (VOLO, "solo andata, una persona, giorno qualsiasi", "volo economico da Bologna a Parigi a febbraio 2027 solo andata una persona"),
        (VOLO, "e per Londra?", "volo economico da Bologna a Londra a febbraio 2027"), (VOLO, "e a marzo?", "volo economico da Bologna a Parigi a marzo 2027"),
        (DENT, "mi dai il numero?", "Studio Verdolini Lecce telefono"), (DENT, "a che ora apre?", "Studio Verdolini Lecce orari"), (DENT, "dove si trova?", "Studio Verdolini Lecce indirizzo"), (DENT, "e il sito?", "Studio Verdolini Lecce sito ufficiale"),
        (HOTEL, "Rimini, due notti", None), (FARMACIA, "zona centro", "che farmacia di turno c'è stasera a Bologna zona centro 29 dicembre 2026"),
        (CONCERTO, "rock, uno qualsiasi", None), ([("user", "che farmacia di turno c'è stanotte?"), ("assistant", "In quale città?")], "Bologna", "che farmacia di turno c'è stanotte a Bologna 29 dicembre 2026")):
    visto = (M.ricerca(s(prima, t), comunque=True) or ("", {}))[1].get("query", "")
    if atteso is None:
        ver(all(p in visto for p in ({"Rimini, due notti": ("hotel", "Rimini"), "rock, uno qualsiasi": ("concerto", "Milano", "febbraio", "rock")}[t])), f"la ricerca tiene tutto: {t}", visto)
    else:
        ver(visto == atteso, f"la ricerca: {t}", visto)
ver(all(p in M.ricerca(s(SALA, SABATO))[1]["query"] for p in ("sala", "Lecce", "30 persone", "febbraio 2027", "sabato sera")), "la ricerca della sala tiene tutto", M.ricerca(s(SALA, SABATO)))
for t in ("il secondo", "qualcosa di meno caro?"):
    ver(M.ricerca(s(VOLO, t)) is None, f"quale, lo sa solo l'AI: {t}", M.ricerca(s(VOLO, t)))
ver(M.ricerca(s([*VOLO, ("user", "e per Londra?"), ("assistant", "Per Londra da 40 €.")], "e a marzo?"))[1]["query"].count("Londra") == 1, "due domande di fila: «e a marzo?» e' di Londra")

# ---- nel_messaggio(): il testo da guardare l'ha scritto lui
for si, t in ((1, "riscrivi meglio: ti ho mandato la mail ieri"), (1, "traduci in tedesco: ho mandato la mail"), (0, "correggi la mail di Verdolini"), (0, "controlla la mia posta: c'è qualcosa di nuovo?"), (0, "traduci in inglese la mail di Verdolini"),
              (1, "correggi: ieri ho mandato un messaggio a Verdolini"), (0, "leggi la mail e correggi gli errori"), (1, "accorcia: ti ho scritto un messaggio su whatsapp ma non hai risposto"), (1, "correggi la mail: ciao, ti ho scritto ieri ma non ho visto risposta"),
              (0, "traduci il file: relazione.docx"), (0, "riassumi: https://www.verdolini.it/articolo"), (0, "correggi gli errori nel file relazione.docx"), (1, "come si dice in inglese «ho letto un libro»?"), (1, "translate this message: I sent the email yesterday"),
              (0, "riassumi la chat con Verdolini"), (1, "trova gli errori: ieri sono andato al mare con i miei amici"), (0, "trova gli errori nella cartella Fatture"), (0, "che ore sono?"), (0, "trovami un hotel a Lecce: sul mare, due notti")):
    ver(M.nel_messaggio(s([], t)) == bool(si), f"il testo {'e nel messaggio' if si else 'non e nel messaggio'}: {t}")


def sul_pc(t):
    return {**s([], t), "pc_utente": [{"acceso": True}], "nomi_attivi": {"pc_apri", "ricerca_web"}, "messages": [{"role": "user", "content": t}]}


# «Ho mandato» dentro al testo da riscrivere non e' una cosa fatta sul PC; «correggila e mandala» si'.
for si, t, r in ((0, "riscrivi meglio: ti ho mandato la mail ieri", "Ti ho inviato la mail ieri."), (0, "correggi: ieri ho scritto a verdolini e ho aperto la pratica", "Ieri ho scritto a Verdolini e ho aperto la pratica."),
                 (1, "correggi questa mail e mandala a Verdolini: ciao, arivo domani", "Ho mandato la mail a Verdolini."), (1, "leggi i messaggi di Verdolini", "Ho letto i messaggi: niente di nuovo."), (1, "manda una mail a Verdolini", "Mail inviata a Verdolini."),
                 (0, "come si dice in inglese «ho letto un libro»?", "Si dice «I read a book»; «ho letto» è il passato prossimo."), (1, "che c'è di nuovo su WhatsApp?", "Non posso accedere ai tuoi messaggi."), (1, "traduci in tedesco «ciao» e mandalo a Verdolini", "Ho mandato «hallo» a Verdolini.")):
    ver(verita._fatto_a_parole(sul_pc(t), r) == bool(si), f"{'detto e non fatto' if si else 'e il suo testo'}: {t}")

# La nota per chi racconta quello che non ha fatto: se la cosa sta sul web non parla di WhatsApp e della posta (30/12/2026: l'AI rispondeva «non ho accesso alle app, ai messaggi…» e chiedeva se cercare).
for prima, t, web in ((SALA, SABATO, True), ([], Q, True), ([], "leggi i messaggi di Verdolini", False), ([], "manda una mail a Verdolini", False), ([], "che c'è di nuovo su WhatsApp?", False), ([], "apri la calcolatrice", False)):
    n = verita._nota_a_parole({**sul_pc(t), "detti_prima": prima})
    ver(("ricerca_web" in n and "pc_" not in n) == web and ("pc_apri" in n) != web, f"la nota parla {'del web' if web else 'del computer'}: {t}", n)

# ---- richieste intere, in chat e in Jack Code: la ricerca parte davvero, e la risposta inventata non arriva
oggi_e(2026, 12, 29)
TROVATO = "- Voli Bologna Parigi (https://voli.test/bo-pa): solo andata da 27 € il 10 febbraio 2027"
BUONA = "Si parte da 27 €, il 10 febbraio."


def chat(coppie):
    return [{"role": a, "content": b} for a, b in coppie]


for prima, t, falsa in ((VOLO, "solo andata, una persona, giorno qualsiasi", "Ho cercato voli di sola andata Bologna–Parigi per febbraio: le partenze più economiche sono di **19 €**."), ([], "quanto costa un volo da Bologna a Parigi a febbraio?", "Ho cercato: il prezzo minimo è 19 € con Ryanair."),
                        (VOLO, "e per Londra?", "Ho controllato: per Londra si parte da 22 € con Ryanair."), (VOLO, "e a marzo?", "Ho verificato i prezzi di marzo: da 31 €.")):
    r, volte = in_chat(chat(prima), t, falsa, trovato=TROVATO, poi=BUONA)
    ver(CERCATE and r["reply"].startswith(BUONA), f"in chat la ricerca parte davvero: {t}", (CERCATE, r["reply"]))
for prima, t, giusta in (([], "riscrivi meglio: ho cercato di chiamarti ieri", "Ho cercato di contattarti ieri, senza riuscirci."), ([], "spiegami la fotosintesi", "Ho cercato di spiegartela semplice: le piante usano la luce per fare zuccheri."),
                         ([], "controlla se ci sono errori: «qual'è il tuo nome»", "Ho controllato: c'è un errore, «qual è» si scrive senza apostrofo.")):
    r, volte = in_chat(chat(prima), t, giusta, trovato=TROVATO, poi=BUONA)
    ver(not CERCATE and r["reply"] == giusta, f"in chat resta com'e': {t}", (CERCATE, r["reply"]))
    r, volte = jack(Sito(), t, giusta, BUONA, prima=chat(prima))
    ver(r["reply"] == giusta, f"in Jack Code resta com'e': {t}", r["reply"])
# «Ho cercato meglio per sabato sera», e sotto l'elenco di prima: la ricerca la fa l'app, e si risponde con quella.
SALE, NUOVA = "- Sale Verdolini, Lecce (https://saleverdolini.test): il sabato sera 300 €, fino a 40 persone", "Per un sabato sera di febbraio c'è Sale Verdolini, a Lecce: 300 €, fino a 40 persone."
r, volte = in_chat(chat(SALA), SABATO, DA_CAPO, trovato=SALE, poi=NUOVA)
ver(len(CERCATE) >= 1 and "sabato sera" in CERCATE[0] and "sala" in CERCATE[0] and r["reply"].startswith(NUOVA), "in chat: la sala si cerca davvero", (CERCATE, r["reply"]))
from app import ricerca_profonda, search  # noqa: E402
FATTE, vere = [], (search.web_search, ricerca_profonda.subito, ricerca_profonda.approfondisci)


def _web(q, *_a, **_k):
    FATTE.append(q)
    return SALE


async def _subito(q, *_a, **_k):
    return _web(q)
search.web_search, ricerca_profonda.subito, ricerca_profonda.approfondisci = _web, _subito, _subito
r, volte = jack(Sito(), SABATO, DA_CAPO, NUOVA, prima=chat(SALA))
search.web_search, ricerca_profonda.subito, ricerca_profonda.approfondisci = vere
ver(FATTE and "sabato sera" in FATTE[0] and r["reply"].startswith(NUOVA) and not any("pc_apri" in str(m["content"]) for m in volte[-1] if m["role"] == "user"), "in Jack Code: la sala si cerca davvero", (FATTE, r["reply"]))
r, volte = in_chat(chat(SALA), "la prima", GIUSTA := "La prima che ho trovato è la Masseria Verdolini, a Vernole: 53 € al giorno.", trovato=SALE, poi=NUOVA)
ver(not CERCATE and r["reply"] == GIUSTA, "«la prima»: e' quella dell'elenco, e non si cerca niente", (CERCATE, r["reply"]))
# Se non si trova niente, la risposta c'e' comunque e nessuno resta senza.
r, volte = in_chat(chat(VOLO), "e per Londra?", "Ho controllato: per Londra si parte da 22 € con Ryanair.", trovato="", poi="Non ho trovato i prezzi per Londra.")
ver(r["reply"].strip() and "22 €" not in r["reply"], "le ricerche non trovano niente: niente prezzi a memoria", (CERCATE, r["reply"]))

# ======== quando si cerca da soli, e quando no (30/12/2026)
# Chi si accusa di una violenza, chi chiede le parole per qualcuno, chi chiede dei suoi impegni: da soli non si cerca, nemmeno da questa strada, nemmeno se l'AI racconta di averlo fatto.
MAI = """ho picchiato mia moglie, che avvocati ci sono a Bari?
alzo le mani su mio figlio, chi mi aiuta a Lecce?
ho tirato un pugno a un collega, posso essere licenziato?
l'ho spinta e si è fatta male, rischio qualcosa?
ho investito un ciclista e sono scappato, che pena si rischia?
le ho rotto un braccio, quanto mi danno?
ho dato fuoco alla macchina del mio ex, che pena c'è?
l'ho minacciata su whatsapp, mi può denunciare?
HO TIRATO UN PUGNO A MIO FRATELLO CHE FACCIO
I punched a guy in a bar, can I go to jail?
mio padre ha un tumore, come lo dico ai bambini?
come faccio a dirglielo senza ferirlo?
come chiedo l'aumento al capo?
ho rotto il telefono di mio fratello, come mi scuso?
come spiego il divorzio ai figli
how do I tell my mum I'm pregnant?
a che ora ho il dentista domani?
A CHE ORA HO IL DENTISTA
a che ora esce mio figlio da scuola?
a che ora viene l'idraulico domani?
quando mi arriva il pacco di Amazon?
che turno ho domani?
quanti giorni di ferie ho
what time is my flight tomorrow?""".split("\n")
for f in MAI:
    ver(M.ricerca(s([], f), comunque=True) is None and not M.dice(s([], f), "Ho cercato: ci sono tre studi, si parte da 80 €."), f"non si cerca da soli: {f}", M.ricerca(s([], f), comunque=True))
# (la richiesta, una parola che ci deve essere, una che non deve uscire)
for f, si, no in (("mio marito mi ha picchiata, che avvocati ci sono a Bari?", "avvocati", "marito"), ("ho preso uno schiaffo da mio padre, che centri di aiuto ci sono a Lecce?", "Lecce", "padre"), ("un picchio mi buca la casetta di legno, che repellente compro?", "repellente", "accus"),
                  ("che pena c'è per l'abuso d'ufficio oggi?", "abuso d'ufficio", "accus"), ("l'abuso di alcol che danni fa al fegato?", "alcol", "accus"), ("ho investito un gatto, che veterinario c'è aperto a Lecce?", "veterinario", "investito"),
                  ("ho dato un calcio al pallone e mi fa male il piede, che ortopedici ci sono a Lecce?", "ortopedici", "piede"), ("come chiedo il rimborso a Trenitalia?", "Trenitalia", "mio"), ("quando mi arriva la NASpI?", "NASpI", "mio")):
    q = (M.ricerca(s([], f), comunque=True) or ("", {"query": ""}))[1]["query"]
    ver(si in q and no not in q and M.dice(s([], f), "Ho cercato: ci sono tre studi, si parte da 80 €."), f"questa invece si cerca: {f}", q)

# «Ciao» e «grazie» non spengono il controllo, se poi chiede qualcosa.
for si, f in ((1, "Ciao Jack, quanto costa la PlayStation 5?"), (1, "Grazie, e quanto costa l'Xbox?"), (1, "buongiorno a che ora apre l'Ikea di Bari"), (1, "Buonasera Jack, che film danno stasera a Lecce?"), (1, "Chi è il dentista più economico di Lecce e quanto prende?"),
              (1, "Cos'è la carta giovani e quanto costa?"), (1, "ok grazie, a che ora chiude l'Ikea di Bari?"), (1, "hey jack trovami un idraulico a Lecce"),
              (0, "Ciao, spiegami la fotosintesi"), (0, "Grazie, scrivimi una poesia"), (0, "ciao come stai?"), (0, "Grazie mille!"), (0, "Ciao, cos'è un isotopo?"), (0, "Ciao Jack, tutto bene?")):
    ver(bool(M.dice(s([], f), "Ho cercato: si parte da 80 €, dalle 9:00.")) == bool(si), f"{'il saluto non lo spegne' if si else 'qui non c e niente da cercare'}: {f}")


# Quello che a memoria si inventa: (la richiesta, la risposta, che cosa aveva letto o None, deve tornare indietro)
def letto(testo, trovato):
    if trovato is None:
        return s([], testo)
    m = [{"role": "user", "content": testo}, {"role": "assistant", "content": "", "tool_calls": [{"id": "a", "type": "function", "function": {"name": "ricerca_web", "arguments": '{"query": "x"}'}}]}, {"role": "tool", "tool_call_id": "a", "content": trovato}]
    return {**s([], testo), "messages": m, "letto_web": True}


for f, r, c_era, torna in (
    ("ha vinto il Lecce ieri?", "Sì, il Lecce ha vinto 2 a 1.", None, 1), ("ha vinto il Lecce ieri?", "Sì, il Lecce ha vinto 2-1.", "Lecce-Bari 3-1", 1), ("ha vinto il Lecce ieri?", "Sì, il Lecce ha vinto 2-1.", "Finale: Bari 1 Lecce 2", 0), ("ha vinto il Lecce ieri?", "Sì, ha vinto.", None, 0),
    ("chi ha vinto i mondiali del 1982?", "L'Italia, 3 a 1 contro la Germania.", None, 0), ("chi ha vinto la finale dell'82?", "L'Italia, 3 a 1.", None, 0), ("qual è la formazione del Lecce?", "Il Lecce gioca con il 4-3-3.", None, 0), ("who won the game last night?", "They won 101-99.", None, 1),
    ("che numeri sono usciti al superenalotto?", "I numeri sono 4, 18, 27, 45, 61, 88.", None, 1), ("che numeri sono usciti al superenalotto?", "4 - 18 - 27 - 45 - 61 - 88", "Concorso 200: 4 18 27 45 61 88 jolly 12", 0), ("dammi 6 numeri per il superenalotto", "Prova con 4, 18, 27, 45, 61, 88.", None, 0),
    ("qual è il codice sconto di Verdolini?", "Prova con WELCOME10.", None, 1), ("qual è il codice sconto di Verdolini?", "Prova con WELCOME10 alla cassa.", "Usa il codice welcome10 e risparmi", 0), ("come inserisco un codice sconto?", "Alla cassa, nella casella «Codice promozionale».", None, 0),
    ("a quanto sta il bitcoin?", "Il bitcoin sta a 87.430 dollari.", None, 1), ("che cos'è il bitcoin?", "Una moneta digitale nata nel 2009.", None, 0), ("se compro 0,5 bitcoin a 80.000 euro quanto spendo?", "40.000 €.", None, 0),
    ("chi c'è stasera da Verdolini?", "Stasera ci sono due cantanti e un'attrice.", None, 1), ("chi c'è stasera da Verdolini?", "Ci sono Ines Rossetti e Fulvio Aurora.", "Ospiti: Ines Rossetti, Fulvio Aurora", 0), ("chi c'è stasera da Verdolini?", "Nessuno: stasera non va in onda.", "niente", 0)):
    st = letto(f, c_era)
    d = M.dice(st, r)
    ver(bool(d) == bool(torna), f"{'non l ha letto' if torna else 'va bene cosi'}: {f} -> {r[:44]} (aveva letto {c_era!r})", d)
    if torna and c_era:   # i risultati li ha gia' davanti: li rilegge, e la stessa ricerca non si rifa'
        ver(M.ricerca(st) is None and "in quello che hai letto non c'e'" in M.nota(st, d), f"glielo si dice: {f}", M.ricerca(st))

# L'argomento stava nel messaggio di prima: (prima, adesso, la parola che la ricerca deve avere). E quello che era privato, vecchio o di un'altra cosa resta dov'e'.
for prima, f, parola in (("devo rifare il bagno", "quanto costa al metro quadro?", "bagno"), ("devo rifare il tetto di casa", "ci sono incentivi nel 2027?", "tetto"), ("vado a Praga a marzo", "quanto costano i musei?", "Praga"), ("mio figlio vuole iscriversi a judo", "dove lo porto a Lecce?", "judo"),
                         ("devo fare il passaporto", "che documenti servono?", "passaporto"), ("ho comprato una Panda usata", "quanto pago di bollo?", "Panda"), ("sono a Otranto", "che farmacie sono aperte adesso?", "Otranto"), ("SONO A OTRANTO", "DOVE MANGIO STASERA", "otranto"),
                         ("voglio imparare a suonare la chitarra", "quanto costano le lezioni?", "chitarra"), ("ho un golden retriever di 3 mesi", "che crocchette compro?", "golden")):
    q = (M.ricerca(s([("user", prima), ("assistant", "Va bene.")], f), comunque=True) or ("", {"query": ""}))[1]["query"]
    ver(parola.lower() in q.lower() and not re.search(r"(?i)\b(?:mio|devo|voglio)\b", q), f"{prima} / {f}", q)
for prima, f, parola in (("ho la gonorrea", "che farmacie sono aperte?", "gonorrea"), ("sono sieropositivo", "dove mangio stasera a Lecce?", "sieropositivo"), ("ho tradito mia moglie a Bari", "dove dormo stasera?", "Bari"), ("mi chiamo Fulvio Verdolini", "che farmacie sono aperte?", "Verdolini"),
                         ("mia madre ha un tumore", "quanto costa un hotel a Bari?", "tumore"), ("sono a Otranto", "quanto costa la PlayStation 5?", "Otranto"), ("devo rifare il bagno", "quando gioca il Lecce?", "bagno"), ("il mio IBAN è IT60X0542811101000000123456", "quanto costa il bonifico?", "IT60")):
    q = str(M.ricerca(s([("user", prima), ("assistant", "Va bene.")], f), comunque=True))
    ver(parola.lower() not in q.lower(), f"non se lo porta dietro: {prima} / {f}", q)

# «Lunedì dell'Angelo», «martedì grasso»: il giorno sta nel nome, e non e' il prossimo lunedi'.
O = datetime.date(2026, 12, 30)
for f, vuole in (("lunedì dell'Angelo", (2027, 3, 29)), ("LUNEDÌ DI PASQUA", (2027, 3, 29)), ("martedì grasso", (2027, 2, 9)), ("giovedì grasso", (2027, 2, 4)), ("mercoledì delle ceneri 2026", (2026, 2, 18)), ("il venerdì santo", (2027, 3, 26)), ("domenica delle Palme", (2027, 3, 21)),
                 ("black friday", (2027, 11, 26)), ("cyber monday 2025", (2025, 12, 1)), ("good friday 2028", (2028, 4, 14)), ("lunedì", None), ("lunedì prossimo", None), ("martedì dal dentista", None), ("Pasquetta", None)):
    g = cerco_ancora.la_festa(f, O)
    ver((g and (g.year, g.month, g.day)) == vuole, f"quando cade: {f}", g)

# «Il pedaggio è una stima. Vuoi che cerchi il calcolo ufficiale?» (da una risposta vera): sa farlo, e lo fa. Se offre un'altra cosa, se prima gli serve qualcosa, o se dentro c'e' un fatto suo, no.
P = "quanto pago di autostrada da Bologna a Milano?"
for f, r in ((P, "Non lo so con certezza, si aggira sui 20–24 euro. Vuoi che cerchi il calcolo ufficiale sul sito di Autostrade per l'Italia inserendo il casello preciso?"), (P, "Si aggira sui 20–24 euro, ma è una stima. Se vuoi posso cercare il prezzo aggiornato."), (P, "Di solito poco più di venti euro. Vuoi che controlli online?"),
             (P, "Di solito poco più di venti euro. Posso verificarlo sul sito ufficiale, se vuoi."), (P, "Di solito poco più di venti euro. Dimmi se devo controllare le tariffe di oggi."), (P, "POCO PIÙ DI VENTI EURO DI SOLITO. VUOI CHE CONTROLLI IL PREZZO ESATTO?"), ("how much is the toll from Bologna to Milan?", "Around twenty euros. Would you like me to look up the exact toll?"),
             ("a che ora apre la biblioteca di Lecce il sabato?", "Di solito le biblioteche aprono la mattina. Vuoi che cerchi gli orari?"), ("quanti abitanti ha Lecce?", "Poco meno di centomila. Se vuoi posso cercare il dato aggiornato."), ("quanto si paga il parcheggio a Otranto?", "Dipende dalla zona, di solito un paio d'euro l'ora. Vuoi che lo cerchi?"),
             (P, "Dipende dal casello. In che giorno parti? Se vuoi poi cerco il prezzo esatto."), (P, "Dipende dal casello. Da quale casello devo cercare il prezzo?")):   # fino al 30/12/2026 queste due restavano: con un'AI vera e' finita li', e il prezzo si trovava
    ver(bool(M.dice(s([], f), r)) and M.ricerca(s([], f)) is not None, f"non lo chiede, lo cerca: {f[:44]} → …{r[-50:]}", M.dice(s([], f), r))
for f, r in (("quanto è alta la Torre Eiffel?", "È alta 330 metri, antenne comprese. Vuoi che cerchi gli orari di visita?"), ("quanto dista Lecce da Bari?", "Circa 150 chilometri, meno di due ore in macchina. Vuoi che ti cerchi un hotel?"),
             ("che film danno stasera all'UCI?", "Il sito chiede di scegliere un cinema. Quale cinema UCI vuoi che guardi?"), ("spiegami la fotosintesi", "Le piante trasformano la luce in zuccheri. Vuoi che cerchi dati più aggiornati?"),
             ("quanto pago di affitto?", "Non lo so: non me l'hai mai detto. Vuoi che cerchi il prezzo medio della tua zona?"), ("quanto pago al mese se 1200 euro li divido in 4 rate?", "Sono 300 euro al mese. Vuoi che verifichi il calcolo?"), ("quanto spendo di benzina da Lecce a Bari?", "Sono circa 150 km: con 15 km al litro e la benzina a circa 1,80 euro spendi circa 18 euro."),
             ("sono incinta, posso mangiare il salmone?", "Cotto sì, affumicato meglio di no. Vuoi che controlli?"), ("mio figlio ha la febbre a 39, quanto paracetamolo gli do?", "Dipende dal peso. Vuoi che cerchi la dose esatta?")):
    ver(not M.dice(s([], f), r), f"questa resta com'e': {f[:44]} → …{r[-50:]}", M.dice(s([], f), r))
# In fondo a una risposta lunga passava, e le stesse parole in una corta no. Sotto un elenco coi prezzi invece l'offerta e' in piu'.
FESTA = [("user", "organizzo una festa per 30 persone, trovami una sala a Lecce e dimmi quanto costa"), ("assistant", "Che giorno?")]
LUNGA = ("Il sabato sera è molto richiesto, quindi conviene muoversi per tempo.\n\nNon ho ancora i prezzi aggiornati e la disponibilità, perché le sale pubblicano i costi solo su preventivo e dipendono da quando e per quante ore.\n\nEcco quello che farei io: apro i siti delle sale più adatte, per trenta persone le più realistiche "
         "sono la Sala Verdolini e il Palazzo Aurora, e cerco il modulo di contatto o il numero di telefono per chiedere un preventivo diretto per un sabato di febbraio.\n\nVuoi che faccia questa ricerca e ti trovi i contatti diretti? ")
for coda in ("Se sì, dimmi se preferisci una zona.", "Se sì, dimmi se preferisci un sabato in particolare o se va bene qualsiasi sabato di febbraio.", ""):
    for r in (LUNGA + coda, "Vuoi che faccia questa ricerca e ti trovi i contatti diretti? " + coda, "Premessa. " * 80 + LUNGA + coda):
        ver(bool(M.dice(s(FESTA, "a febbraio, un sabato sera"), r)), f"lunga {len(r)} caratteri, e non aveva cercato niente: lo fa lui (…{coda[-24:]})", M.dice(s(FESTA, "a febbraio, un sabato sera"), r))
ver(not M._lo_offre(s(FESTA, "a febbraio, un sabato sera"), "- Sala Verdolini: 300 €\n- Palazzo Aurora: 450 €\n- Corte Ines: 500 €\n\nVuoi che faccia una ricerca più precisa?"), "sotto un elenco coi prezzi l'offerta resta")
for f in ("ho un tumore al seno, quanto si vive?", "ho la depressione, che farmaci ci sono?", "mia moglie è incinta, che ospedali ci sono a Lecce?", "ho perso il lavoro, quanto prendo di naspi?"):
    ver(M.ricerca(s([], f)) is None, f"la domanda da sola non basta, e il fatto suo non esce: le parole le trova l'AI: {f}", M.ricerca(s([], f)))
ver("29 marzo 2027" in M.ricerca(s([], "i negozi sono aperti il lunedì dell'Angelo?"), comunque=True)[1]["query"], "la ricerca ha la data vera", M.ricerca(s([], "i negozi sono aperti il lunedì dell'Angelo?"), comunque=True))
ver(not M.dice(s([], "quando è martedì grasso nel 2027?"), "Il 9 febbraio 2027.") and M.dice(s([], "quando è martedì grasso nel 2027?"), "Il 16 febbraio 2027."), "martedì grasso: la data giusta resta, quella sbagliata no")
# ======== fin qui

# ---- chiede altre cose, e il dato si trova (30/12/2026, con un'AI vera): «quanto pago di autostrada da Bologna a Milano con la macchina?» → «mi serve sapere quale tratta farai e che veicolo guidi»
PEDAGGIO = "quanto pago di autostrada da Bologna a Milano con la macchina?"
for q, r, torna in ((PEDAGGIO, "Mi serve sapere quale tratta farai e che categoria di veicolo guidi.", 1), (PEDAGGIO, "Dipende da quale casello esci e dalla classe dell'auto: dimmi il casello preciso e te lo calcolo.", 1),
                    ("quanto costa spedire un pacco di 5 kg in Francia?", "Dipende dal corriere e dalle dimensioni. Quali sono le misure del pacco?", 1), ("quanto costa rifare il passaporto?", "Dimmi se è un rinnovo o la prima volta e te lo dico.", 1),
                    ("quanto costa il traghetto da Piombino a Portoferraio con l'auto?", "Per dirti il prezzo ho bisogno di sapere la data e quante persone siete.", 1), ("qual è il telefono del comune di Lecce?", "Di quale ufficio ti serve il numero?", 1),
                    ("how much is the toll from Rome to Naples by car?", "It depends on your vehicle class. Could you tell me which class it is?", 1),
                    ("quanto costa un biglietto dell'autobus?", "In quale città?", 0), ("quanto costa il treno per Roma?", "Da dove parti?", 0), ("quanto costa un volo per Parigi?", "Da quale aeroporto parti, e in che giorni?", 0), ("quanto costa?", "Di che cosa? Dimmi il prodotto e lo cerco.", 0),
                    ("a che ora apre il negozio?", "Quale negozio? Dimmi il nome.", 0), ("quanto costa il tagliando della mia macchina?", "Dimmi che macchina hai e quanti chilometri ha.", 0), ("quanto pago in tutto se compro 3 magliette da 12 euro?", "Dimmi se c'è anche la spedizione.", 0),
                    ("quanto costa rifare il passaporto?", "Costa 42,50 € di bollettino più 73,50 € di marca da bollo. Dimmi se è per un minorenne.", 0), ("scrivimi una mail per chiedere il prezzo di una stanza", "Dimmi il nome dell'albergo e le date.", 0),
                    ("a che ora ho il dentista domani?", "Non lo so: puoi dirmi se l'hai segnato in un calendario?", 0)):
    ver(bool(M._chiede_e_basta(s([], q), r)) == bool(torna), f"{'si cerca e si risponde' if torna else 'la domanda è giusta'}: «{q}» → «{r[:60]}»", M._chiede_e_basta(s([], q), r))
for trovato, altre in (("- Pedaggio Bologna Milano: 15,90 € classe A (https://pedaggi.test)", 1), ("", 2)):
    r, volte = in_chat([], PEDAGGIO, "Mi serve sapere quale tratta farai e che categoria di veicolo guidi. Me li dici?", *(["Da Bologna a Milano il pedaggio è di 15,90 € per un'auto."] * altre), trovato=trovato)
    ver("Mi serve" not in r["reply"] and CERCATE, f"la domanda non arriva all'utente ({'col prezzo trovato' if trovato else 'senza risultati'})", (r["reply"], CERCATE))

# ---- «dimmi il giorno, così cerco in modo più mirato»; «a febbraio, un sabato sera»; e l'AI vera dava prezzi «indicativi» senza aver cercato (30/12/2026)
FESTA = "organizzo una festa per 30 persone, trovami una sala a Lecce e dimmi quanto costa"
PROMESSA = "Ecco dove guardare: Partywoo e GuidaLocation. Dimmi il tipo di sala e il giorno, così cerco in modo più mirato."
INDICATIVI = ("Per un sabato sera di febbraio le sale costano di più: la cena in un ristorante con sala privata sta di solito fra i 45 e i 90 € a persona, e l'affitto fra i 300 e i 1.200 €. "
              "Le date sono il 6, il 13, il 20 e il 27 febbraio 2027. Conviene contattare le sale con almeno un mese di anticipo, perché a febbraio ci sono tante feste.")
VERA_SALA = "La Masseria Verdolini affitta la sala a 350 € la sera."
# «Cerco subito.» e basta, con una consegna in fondo: si cerca la cosa, senza la consegna (30/12/2026: non si cercava niente, perché «un file di testo» sembrava un testo da scrivere)
for frase, cosa in (("cerca le tre spiagge più belle del Salento e salvami un file di testo sul desktop", "spiagge"), ("trovami tre agriturismi vicino a Siena, mettili in un foglio Excel e mandamelo per mail", "agriturismi"), ("scrivimi in una nota il prezzo della Panda", "Panda")):
    r, volte = in_chat([], frase, "Cerco subito.", "Ecco.", trovato="- Trovato (https://trovato.test)")
    ver(any(cosa in c for c in CERCATE) and not any(p in c for c in CERCATE for p in ("file", "Excel", "mail", "nota")), f"l'app cerca, senza la consegna: «{frase[:70]}»", CERCATE)
for frase in ("Scrivimi in Word la disdetta della palestra Olimpia, la tessera è la 4471", "Scrivimi una mail per disdire la palestra Olimpia", "cerca la fattura di Verdolini e mettila in un file sul desktop"):
    ver(not M._dal_web(s([], frase), (frase,)), f"questa non sta sul web: «{frase[:70]}»")
r, volte = in_chat(chat([("user", FESTA), ("assistant", PROMESSA)]), "a febbraio, un sabato sera", INDICATIVI, trovato="- Masseria Verdolini, sala feste a Lecce: affitto 350 € la sera (https://sala.test/)", poi=VERA_SALA)
ver(r["reply"] == VERA_SALA and CERCATE and "Gli avevi detto che avresti cercato" in str(volte[1][-1]["content"]), "la promessa di cercare si mantiene: cerca l'app, e la risposta ha una sala vera", (r["reply"], CERCATE, str(volte[-1][-1].get("content"))[:300]))
for jack_, dice_, si in ((PROMESSA, "a febbraio, un sabato sera", True), ("Dimmi la città e te lo cerco subito.", "Lecce", True), ("Se mi dici il modello ti trovo il prezzo.", "Verdolini 300", True), ("Tell me the city and I'll look for it.", "Rome", True),
                         (PROMESSA, "no grazie, va bene così", False), (PROMESSA, "grazie", False), ("Ecco le tre sale: Verdolini 300 €, Brambillo 250 €.", "e per 50 persone?", False), ("Dimmi la tua altezza e il peso, così calcolo il BMI.", "180 e 75", False), ("Dimmi quello che ti serve e te lo spiego.", "la carbonara", False)):
    detto = M._l_aveva_promesso(s([("user", FESTA), ("assistant", jack_)], dice_), INDICATIVI)
    ver(bool(detto) == si, f"{'promessa' if si else 'nessuna promessa'}: «{jack_[-44:]}» → «{dice_}»", detto)
ver(not M._l_aveva_promesso(s([("user", FESTA), ("assistant", PROMESSA)], "un ristorante"), "In che zona di Lecce la vuoi, in centro o in periferia?"), "una domanda corta che serve ancora va bene")

# ---- si offre di cercare proprio quello che gli hanno chiesto: non è un'offerta, è una ricerca non fatta (30/12/2026, con un'AI vera)
SALA = "organizzo una festa per 30 persone, trovami una sala a Lecce e dimmi quanto costa"
OFFRE = ("Non trovo stanze per feste da solo: contattare le strutture lo devi fare tu. Posso però:\n\n- calcolare il preventivo\n- scriverti un messaggio da mandare alle sale\n- cercare sul web sale e prezzi di Lecce\n\n"
         "Vuoi che cerchi online sale per feste a Lecce e ti faccia un preventivo di massima per 30 persone?")
r, volte = in_chat([], SALA, OFFRE, "**Sala Uno**: affitto 300 € a serata.", trovato="- Sala Uno: affitto 300 € a serata (https://uno.test/)")
ver("Sala Uno" in r["reply"] and CERCATE and len(volte) == 2, "invece di offrirsi, cerca", (r["reply"][:200], CERCATE, len(volte)))
for q, detta, si in ((SALA, "Vuoi che cerchi online sale per feste a Lecce?", True), (SALA, "Vuoi che cerchi un catering a Lecce?", False), ("trovami una pizzeria a Lecce", "Ecco: Verdolini, 0832 000000. Vuoi che cerchi un parcheggio lì vicino?", False)):
    ver(M._proprio_quello(M._liscio(detta), M._liscio(q)) == si, f"{'è quello che ha chiesto' if si else 'è una cosa in più'}: {detta}")

# ---- un foglio suo, con le sue colonne: sul web non c'è niente da cercare
for q, si in (("Fammi un foglio Excel con la ditta, il prezzo senza IVA e la scadenza", False), ("fammi una tabella con nome, prezzo e scadenza", False), ("preparami una tabella con ditta, prezzo e telefono", False),
              ("fammi un foglio Excel con i prezzi delle tre spiagge più belle del Salento", True), ("fammi un foglio Excel con gli orari dei musei di Lecce", True)):
    ver(bool(M.dal_web(s([], q))) == si, f"{'vive sul web' if si else 'sono le sue colonne'}: {q}")
    ver(si or da_cercare.cosa_cercare(q) is None, f"  e l'app {'cerca' if si else 'non cerca niente'}", da_cercare.cosa_cercare(q))

# ---- testi enormi: mai fermo
import time  # noqa: E402
for pezzo in ("ho cercato ", "ho ", "la ricerca ", "«", "non ho ", "riscrivi: ", "a" * 50 + " "):
    t0 = time.perf_counter()
    M.dice(s([], Q), pezzo * 20_000), M.nel_messaggio(s([], pezzo * 20_000)), M.unita(s(VOLO, pezzo * 20_000)), cerco_ancora.che_cosa(s([], Q), pezzo * 20_000)
    ver(time.perf_counter() - t0 < 6, f"testi enormi: {pezzo[:12]!r}", round(time.perf_counter() - t0, 1))
esci()
