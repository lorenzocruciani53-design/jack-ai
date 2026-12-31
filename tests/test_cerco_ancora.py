"""«I prezzi li trovi su TicketOne», «non ho trovato un concorso aperto», il telefono scritto a memoria: prima di dirlo Jack cerca ancora, da solo (cerco_ancora.py, 28/12/2026). python test_cerco_ancora.py"""
from richiesta_intera import CERCATE as IN_CHAT, R, FATTI, Sito, esci, in_chat, jack, oggi_e, ver  # noqa: E402  (vuota le chiavi: va per primo)

import asyncio  # noqa: E402
import datetime  # noqa: E402
import types  # noqa: E402

from app import cerca_bene, ricerca_profonda, search, webpage  # noqa: E402
from app import cerco_ancora as C  # noqa: E402

cerca_bene.ADESSO.set(datetime.datetime(2026, 12, 28, 16, 0))
CONCERTO = "trovami un concerto a Milano a febbraio e dimmi quanto costano i biglietti"
TAB = ("Ecco i concerti a Milano a febbraio 2027:\n\n| Data | Artista | Luogo |\n|---|---|---|\n| 3 febbraio | Editors | Alcatraz |\n| 5, 6 e 7 febbraio | Sfera Ebbasta | Unipol Dome |\n"
       "| 19 febbraio | Amedeo Minghi | Teatro Dal Verme |\n\n")


def stato(chiesto, passi=("ricerca_web(query=x)",), letti=(), **altro):
    return {"chiesto": chiesto, "user_message": chiesto, "nomi_attivi": {"ricerca_web", "leggi_pagina_web"}, "letto_web": True, "messages": [{"role": "tool", "content": t} for t in letti],
            "quaderno": types.SimpleNamespace(passi=[(p, True, "") for p in passi]), **altro}


def manca(chiesto, risposta, **altro):
    return C.che_cosa(stato(chiesto, **altro), risposta)


print("== il dato che voleva, riga per riga")
for coda in ("Per i prezzi dei biglietti guarda su TicketOne.", "I prezzi li trovi su TicketOne.", "I prezzi si trovano sui siti di vendita ufficiali (TicketOne, Vivaticket).", "Se vuoi, cerco il prezzo di un artista specifico.", "I biglietti sono in vendita su TicketOne.",
             "Il costo dei biglietti varia: verifica sul sito ufficiale.", "Al momento non sono riuscito a trovare i prezzi.", "Prices are not listed on the page.", ""):
    m = manca(CONCERTO, TAB + coda)
    ver(m and len(m.ricerche) == 3 and not m.altre, f"tre concerti senza prezzo, tre ricerche: «{coda or '(non ne parla nemmeno)'}»", m)
m = manca(CONCERTO, TAB)
ver(m.ricerche[0] == "3 febbraio 2027 Editors Alcatraz Milano prezzo biglietti" and m.corte[0] == "Editors Milano febbraio 2027 prezzo biglietti", "con la data, l'anno, il posto e la citta'; e una piu' corta per riprovare", m)
ver(m.ricerche[1].startswith("5 6 e 7 febbraio 2027 Sfera Ebbasta Unipol Dome"), "... anche con piu' giorni", m.ricerche)
m = manca(CONCERTO, "- **3 febbraio** – Editors, Alcatraz: 43,70 €\n- **5 febbraio** – Sfera Ebbasta, Unipol Dome\n\nPer Sfera Ebbasta il prezzo non l'ho trovato.", letti=("Editors, 3 febbraio, Alcatraz. Biglietti da 43,70 €",))
ver(m and len(m.ricerche) == 1 and "Sfera" in m.ricerche[0] and "una delle cose" in m.perche, "si cerca solo quella che manca", m)
m = manca("trovami tre agriturismi vicino a Siena con la piscina e dimmi quanto costano a luglio", "1. **Podere Verdolini** (Asciano): fino a 6 posti, con vista sulle colline e un grande giardino per i bambini\n2. **Cascina Brambillo** – San Gimignano\n3. **Il Tiglio**\n\nI prezzi non sono indicati.")
ver(m and [x.split()[0] for x in m.ricerche] == ["Podere", "Cascina", "Il"] and all("giardino" not in x and x.endswith("prezzo") for x in m.ricerche), "la descrizione al motore di ricerca non serve", m)
m = manca("trovami tre idraulici a Bologna col numero di telefono", "- Idraulica Verdolini\n- Tubi e Tubi\n- Pronto Acqua\n\nI numeri di telefono li trovi su PagineGialle.")
ver(m and m.ricerche[0] == "Idraulica Verdolini Bologna telefono", "i numeri di telefono: lo stesso", m)
ver(len(manca(CONCERTO, "\n".join(f"- {n} febbraio – Cantante Verdolini {n}, Alcatraz" for n in range(1, 20))).ricerche) == C.PER_RIGA, "venti righe: le prime nove, non venti ricerche insieme")

print("== un orario scritto «9–20» e' un orario")
ORE = next(d for d in C._DATI if d.parola == "orari")
for f, c_e in (("Museo Egizio 9–20, Museo del Cinema 9–19, MAUTO 10–19", True), ("- Museo Verdolini: 10–18", True), ("lun 9–14", True), ("Lunedì 9-13 e 15-19", True), ("sab/dom 9:30–18:30", True), ("Orari: 18–2", True), ("Monday 9-5", True), ("Tuesday to Friday 10-6", True), ("ouvert de 10h à 18h", True),
               ("Il corso è per bambini di 6–12 anni", False), ("età 6–12", False), ("dal 10–12 gennaio", False), ("il 5-6 gennaio", False), ("sabato 5-6 gennaio", False), ("il biglietto costa 9–20 €", False), ("tra 9-20 euro", False), ("il 10-12-2026", False), ("gruppi di 10–20 persone", False), ("sabato, gruppi di 2-3 persone", False),
               ("ci vogliono 5-15 minuti", False), ("telefono 0832-555014", False), ("taglia 38-40", False), ("è aperto tutti i giorni", False), ("consegna in 48h", False)):
    ver(bool(ORE.c_e.search(C._liscio(f))) == c_e, f"{'orario' if c_e else 'non un orario'}: {f}")
print("== quando va gia' bene, o non e' roba da cercare")
for nome, chiesto, risposta in (
        ("ogni riga ha il suo prezzo", CONCERTO, "- 3 febbraio – Editors: 43,70 €\n- 5 febbraio – Sfera Ebbasta: 55 €\n\nI prezzi possono cambiare."),
        ("e' gratis", CONCERTO, "- 3 febbraio – Coro Verdolini: ingresso gratuito\n- 5 febbraio – Banda di Ferrarola: gratis"),
        ("il prezzo non l'ha chiesto", "trovami un concerto a Milano a febbraio", TAB + "Per i prezzi guarda su TicketOne."),
        ("una cosa sola, coi suoi pezzi", "quanto costa il biglietto del museo di Ferrarola e a che ora apre domenica?", "Il biglietto costa 12 €. Domenica apre alle 9:00.\n- Ridotto ragazzi: 1 €\n- Gratuità: chi ha l'Abbonamento Musei"),
        ("vuole sapere come si fa", "spiegami come si trovano i biglietti dei concerti e quanto costano", "- Vai su TicketOne\n- Cerca l'artista\n\nI prezzi li trovi lì."),
        ("una lettera da scrivere", "scrivimi una lettera per disdire l'abbonamento, col numero di telefono", "- Nome e cognome\n- Indirizzo\n- Numero di telefono\n\nMettici i tuoi dati."),
        ("le righe sono passaggi", "trovami quanto costa il parcheggio a Siena", "- Vai sul sito del Comune\n- Clicca su Parcheggi\n\nCosta 2 € all'ora."),
        ("una domanda all'utente", CONCERTO, "Che genere ti piace?")):
    ver(manca(chiesto, risposta, letti=(risposta,)) is None, f"niente da cercare: {nome}", manca(chiesto, risposta, letti=(risposta,)))
for nome, altro in (("ha gia' cercato da capo", {"cercato_da_capo": True}), ("a voce", {"vocale": True}), ("chat privata", {"privata": True}), ("la ricerca sul web e' spenta", {"nomi_attivi": {"calcola"}}), ("ha letto la posta", {"passi": ("ricerca_web(query=x)", "posta_cerca(testo=x)")}),
                    ("ha letto un suo file", {"passi": ("ricerca_web(query=x)", "pc_leggi_file(file=x)")}), ("non ha ancora cercato", {"passi": (), "letto_web": False}), ("l'utente ha detto di no", {"detto_no": True})):
    ver(manca(CONCERTO, TAB, **altro) is None, f"e nemmeno se {nome}")

print("== lo voleva aperto, ed e' scaduto; non l'ha trovato; a memoria")
BANDO = "trova un concorso aperto per istruttore amministrativo in Emilia Romagna e dimmi quando scade"
m = manca(BANDO, "Ho trovato questo concorso a Valfresca: le domande scadono il 10 settembre 2026.")
ver(m and "10 settembre 2026" in m.perche and m.ricerche[0] == "concorso per istruttore amministrativo in Emilia Romagna scadenza gennaio 2027" and m.altre, "un concorso scaduto a settembre non e' aperto", m)
for r in ("Il concorso di Ferrarola scade il 14 gennaio 2027.", "Quello di Valfresca è scaduto il 10 settembre 2026, quello di Ferrarola scade il 14 gennaio 2027.", "Scade il 28 dicembre 2026, oggi."):
    ver(manca(BANDO, r) is None, f"questo vale ancora: «{r[:60]}»", manca(BANDO, r))
ver(manca("trovami un ristorante aperto stasera a Bologna", "Trattoria Verdolini. La recensione è del 10 settembre 2026, entro le mura.") is None, "«aperto stasera» non e' una scadenza")
m = manca(BANDO, "Non ho trovato un concorso aperto per istruttore amministrativo in Emilia-Romagna.")
ver(m and m.altre and m.ricerche, "«non ho trovato»: si cerca con altre parole", m)
ver(manca("che tempo fa domani a Rimini?", "Domani a Rimini non piove: 12 gradi.") is None, "«non piove» e' la risposta")
FARMACIA = "che farmacia di turno c'è stanotte a Bologna?"
m = manca(FARMACIA, "È di turno la **Farmacia Verdolini**, Via dei Tigli 12, tel. 051 987 6543.", letti=("Farmacie di turno a Bologna: vedi l'elenco.",))
ver(m and "a memoria" in m.perche and any("28 dicembre 2026" in x for x in m.ricerche) and any(x.startswith("Farmacia Verdolini") for x in m.ricerche), "un telefono che non ha letto da nessuna parte: si cerca", m)
ver(manca(FARMACIA, "È di turno la Farmacia Verdolini, Via dei Tigli 12, tel. 051 987 6543.", letti=("Farmacia Verdolini - Via dei Tigli 12 - 051 9876543",)) is None, "... se l'ha letto va bene")

print("== le ricerche dette in un altro modo")
ver(C.lette("1. concorsi istruttore amministrativo Bologna gennaio 2027\n- «bandi comuni Emilia-Romagna»\nEcco le ricerche:\nricerca_web\nciao") == ["concorsi istruttore amministrativo Bologna gennaio 2027", "bandi comuni Emilia-Romagna"], "una per riga, e solo le ricerche",
    C.lette("1. concorsi istruttore amministrativo Bologna gennaio 2027\n- «bandi comuni Emilia-Romagna»\nEcco le ricerche:\nricerca_web\nciao"))
ver("concorso aperto" in C.altri_modi(stato(BANDO))[0]["content"] and "28 dicembre 2026" in C.altri_modi(stato(BANDO))[0]["content"], "l'AI svelta sa che cosa voleva e che giorno e'")

print("== quello che si trova")
P = C.Manca("", (), False, C._DATI[0]._replace(parola="prezzo biglietti"))
ver(P.lo_dice("Editors a Milano. Biglietti da 43,70 € sul circuito ufficiale") and not P.lo_dice("Parcheggio ufficiale Park B, tariffa 10 €") and not P.lo_dice("Il biglietto ordinario ATM costa 2,20 euro") and not P.lo_dice("Biglietti in vendita da lunedì"), "il prezzo del biglietto, non del parcheggio o della metropolitana")
lungo = "Parcheggio 5 €. " + "parole " * 200 + "I biglietti partono da 43,70 € più prevendita. " + "altro " * 200
ver("43,70" in P.intorno(lungo) and len(P.intorno(lungo)) < 270, "di una pagina lunga resta il pezzo che lo dice", P.intorno(lungo))
d = C.senza_doppioni([("uno", "Avviso.\n- A: 1 € (https://a.test/1)\n- B: 2 € (https://b.test/2)"), ("due", "Avviso.\n- A: 1 € (https://a.test/1)"), ("tre", "Avviso.\n- C: 3 € (https://c.test/3)"), ("quattro", "")])
ver([q for q, _t in d] == ["uno", "tre"] and d[0][1].startswith("Avviso.") and not d[1][1].startswith("Avviso."), "la stessa pagina una volta sola, e l'avviso una volta sola", d)

VISTE = []


def risultati(q, quanti=10, recenti=False):
    VISTE.append(q)
    if "Editors" in q:
        return [{"titolo": "Editors a Milano", "url": "https://bigl.test/e", "testo": "Biglietti da 43,70 € sul circuito ufficiale"}]
    if "Sfera" in q:   # nell'anteprima non c'e', nella pagina si'
        return [{"titolo": "Sfera Ebbasta", "url": "https://bigl.test/s", "testo": "Tutte le date del tour"}]
    return [{"titolo": "Minghi", "url": "https://bigl.test/m", "testo": "Biglietti da 36 €"}] if q.startswith("Amedeo") else []


async def pagina(url):
    VISTE.append(url)
    return "Il parcheggio costa 10 € a sera.\n\nSfera Ebbasta all'Unipol Dome: i biglietti partono da 55 € in prevendita.\n\nContatti."


veri = search.risultati_subito, webpage.leggi_pagina
search.risultati_subito, webpage.leggi_pagina = risultati, pagina
for q, corta, vuole, viste in (("3 febbraio Editors Milano prezzo biglietti", "", "43,70", 1), ("5 febbraio Sfera Ebbasta Milano prezzo biglietti", "", "55 €", 2), ("19 febbraio Amedeo Minghi prezzo biglietti", "Amedeo Minghi prezzo biglietti", "36 €", 2), ("Nessuno Verdolini prezzo biglietti", "", "", 1)):
    VISTE.clear()
    x = asyncio.run(ricerca_profonda.col_dato(q, P, None, corta))
    ver((vuole in x if vuole else not x) and len(VISTE) == viste, f"«{q[:34]}»: {'anteprima' if viste == 1 and vuole else 'pagina' if 'Sfera' in q else 'con meno parole' if corta else 'niente'}", (x, VISTE))
search.risultati_subito, webpage.leggi_pagina = veri

print("== la richiesta intera")
CERCATE = []


async def subito(q, siti=None, recente=False):
    CERCATE.append(q)
    return "Passi presi dalle pagine.\n- Bandi: concorso a Ferrarola, scade il 14 gennaio 2027 (https://bandi.test/1)" if "concorso" in q else ""


async def col_dato(q, m, siti=None, corta=""):
    CERCATE.append(q)
    return "" if NIENTE else f"- {q[:30]}: biglietti da {20 + len(CERCATE)} € (https://bigl.test/{len(CERCATE)})"
NIENTE = False
R.ricerca_profonda.subito, R.ricerca_profonda.col_dato = subito, col_dato
R.search.web_search = lambda q, max_results=5: "- Concerti a Milano: 3 febbraio Editors all'Alcatraz, 5, 6 e 7 febbraio Sfera Ebbasta al Dome, 19 febbraio Amedeo Minghi al Dal Verme (https://concerti.test/a)"
PRIMA = [("ricerca_web", {"query": "concerti Milano febbraio 2027"})]
r, v = jack(Sito(), CONCERTO, PRIMA, TAB + "Per i prezzi guarda su TicketOne.", "Editors 21 €, Sfera Ebbasta 22 €, Amedeo Minghi 23 €.")
ver(len(CERCATE) == 3 and "22 €" in r["reply"] and "TicketOne" not in r["reply"], "i prezzi li cerca lui, tutti insieme, e poi risponde", (CERCATE, r["reply"]))
da = next((i for i, m in enumerate(v[-1]) if any(str(t.get("id")).startswith("ancora_") for t in m.get("tool_calls") or ())), 0)   # dopo la nota l'app aggiunge le sue: si parte dalla risposta con le ricerche
ultimi = v[-1][da:da + 5]
ver([m["role"] for m in ultimi] == ["assistant", "tool", "tool", "tool", "user"] and "Editors" in ultimi[0]["content"] and len(ultimi[0]["tool_calls"]) == 3 and "niente a memoria" in ultimi[-1]["content"], "l'AI vede la sua risposta, i tre risultati e che cosa fare", [str(m)[:200] for m in ultimi])
CERCATE.clear()
r, v = jack(Sito(), CONCERTO, PRIMA, TAB, TAB, TAB, TAB)
ver(len(CERCATE) == 3 and len(v) == 3 and "Editors" in r["reply"], "una volta sola: se l'AI riscrive la stessa cosa non ricomincia", (CERCATE, len(v)))
CERCATE.clear()
NIENTE = True
r, v = jack(Sito(), CONCERTO, PRIMA, TAB, "Non deve arrivare qui.")
ver(len(CERCATE) == 3 and len(v) == 2 and "Editors" in r["reply"], "se non salta fuori niente resta la risposta di prima", (r["reply"][:120], len(v)))
NIENTE = False
CERCATE.clear()
oggi_e(2026, 12, 28)   # si cerca quello che scade il mese dopo: col giorno vero questa prova diventava rossa da sola il primo febbraio
r, v = jack(Sito(), BANDO, [("ricerca_web", {"query": "concorso istruttore amministrativo"})], "C'è un concorso aperto a Valfresca: scade il 10 settembre 2026.", "Quello di Ferrarola scade il 14 gennaio 2027.")
ver(any("gennaio 2027" in q for q in CERCATE) and "14 gennaio" in r["reply"], "il concorso ancora aperto", (CERCATE, r["reply"]))
oggi_e()

print("== i nomi di chi conosce non escono nemmeno cosi'")
CERCATE.clear()
r, v = jack(Sito(), "trovami tre ristoranti a Milano per la cena con Giulia Verdolini, col prezzo", [("ricerca_web", {"query": "ristoranti Milano"})], "- Trattoria del Tiglio\n- Da Giulia Verdolini\n- Osteria Brambillo\n\nI prezzi non li ho trovati.", "Ecco.")
ver(CERCATE and not any("Verdolini" in q for q in CERCATE), "il nome dell'invitata non va in un motore di ricerca", CERCATE)

print("== l'elenco scritto in tanti modi: una ricerca per riga, e solo le parole che servono (29/12/2026)")
AGRI, DENT, MUSEI = "trovami tre agriturismi vicino a Siena con la piscina e dimmi quanto costano", "trovami tre dentisti a Lecce col numero di telefono", "quali sono i musei di Torino e quanto costa entrare?"
for che, chiesto, risposta, attese in (
        ("una tabella con l'ora in mezzo", CONCERTO, "| Quando | Ora | Chi | Dove |\n|---|---|---|---|\n| 1 febbraio 2027 | ore 21 | Laura Verdolini | Teatro degli Arcimboldi |\n| 2 febbraio 2027 | ore 21 | Editors | Alcatraz |\n\nI prezzi li trovi su TicketOne.",
         ("Laura Verdolini Milano febbraio 2027 prezzo biglietti", "Editors Milano febbraio 2027 prezzo biglietti")),
        ("«da confermare» nelle caselle", CONCERTO, "| Data | Artista | Luogo | Prezzo |\n|---|---|---|---|\n| 12/02/2027 | The Verdolinis | Fabrique | da confermare |\n| 13/02/2027 | Editors | Alcatraz | non indicato |\n",
         ("The Verdolinis Milano prezzo biglietti", "Editors Milano prezzo biglietti")),
        ("i collegamenti dentro alla riga", CONCERTO, "- **3 febbraio** – Editors (Alcatraz) [biglietti](https://bigl.test/e?x=1)\n- **5 febbraio** – Sfera Ebbasta (Unipol Dome) [biglietti](https://bigl.test/s?x=2)\n\nI prezzi li trovi li'.",
         ("Editors Alcatraz Milano febbraio prezzo biglietti", "Sfera Ebbasta Unipol Dome Milano febbraio prezzo biglietti")),
        ("faccine e note fra parentesi", CONCERTO, "🎸 I concerti:\n- 🎤 3 febbraio – Editors (posti esauriti in tribuna)\n- 🎤 5 febbraio – Sfera Ebbasta\n\nPer i prezzi guarda TicketOne.",
         ("Editors Milano febbraio prezzo biglietti", "Sfera Ebbasta Milano febbraio prezzo biglietti")),
        ("chilometri e descrizioni", AGRI, "1. **Podere Verdolini** (12 km) – piscina e parco\n2. **Cascina Brambillo** (30 km) – San Gimignano\n3. **B&B Il Faro** (a 5 minuti dal centro)\n\nI prezzi non sono indicati.",
         ("Podere Verdolini Siena prezzo", "Cascina Brambillo Siena prezzo", "B&B Il Faro Siena prezzo")),
        ("il nome in grassetto, e il resto sotto", CONCERTO, "1. **Editors**\n   - Dove: Alcatraz\n   - Quando: 3 febbraio 2027, ore 21\n   - Prezzo: 43,70 €\n2. **Sfera Ebbasta**\n   - Dove: Unipol Dome\n   - Quando: 5 febbraio 2027\n   - Prezzo: non indicato\n",
         ("Sfera Ebbasta Milano febbraio 2027 prezzo biglietti",)),
        ("ogni cosa col suo titolo", CONCERTO, "### Editors\n- **Luogo:** Alcatraz\n- **Data:** 3 febbraio\n\n### Sfera Ebbasta\n- **Luogo:** Unipol Dome\n- **Data:** 5 febbraio\n\n### Fonti\n- TicketOne\n\nI prezzi li trovi su TicketOne.",
         ("Editors Milano febbraio prezzo biglietti", "Sfera Ebbasta Milano febbraio prezzo biglietti")),
        ("titoli e una riga sola sotto", AGRI, "**Podere Verdolini**\nPiscina e parco, a 12 km da Siena.\n\n**Cascina Brambillo**\nA San Gimignano, 30 km.\n\n**Come arrivare**\nIn auto dalla superstrada.\n\nPer i prezzi serve scegliere le date.",
         ("Podere Verdolini Siena prezzo", "Cascina Brambillo Siena prezzo")),
        ("«quali sono i musei…»", MUSEI, "- Museo Egizio\n- Mole Antonelliana (Museo del Cinema)\n- Palazzo Reale\n\nI prezzi li trovi sui siti dei musei.",
         ("Museo Egizio Torino prezzo", "Mole Antonelliana Museo del Cinema Torino prezzo", "Palazzo Reale Torino prezzo")),
        ("dentisti", DENT, "1. Dr. Mario Verdolini – via Roma 3\n2. Studio Brambillo\n3. Dott.ssa Laura De Verdis\n\nIl numero non l'ho trovato.", ("Dr. Mario Verdolini Lecce telefono", "Studio Brambillo Lecce telefono", "Dott.ssa Laura De Verdis Lecce telefono"))):
    m = manca(chiesto, risposta, letti=(risposta,))
    ver(m and m.corte == attese, che, m and (m.corte, m.ricerche))
    ver(m and not any(x in " ".join(m.ricerche) for x in ("http", "bigl.test", "🎤", "confermare", "non indicato", "esauriti", "12 km")), f"… e al motore non va altro: {che}", m and m.ricerche)
SOTTO = "**Editors**\nAlcatraz, 3 febbraio, ore 21, da 43,70 €\n\n**Sfera Ebbasta**\nUnipol Dome, 5 febbraio, da 57,50 €\n\nVuoi altro?"
m = manca(CONCERTO, SOTTO, letti=(SOTTO,))
ver(m is None, "il prezzo sta sulla riga sotto al nome: non si cerca niente", m)
print("== il titolo dice dove, e le cose sono quelle sotto")
PREZZO = next(d for d in C._DATI if d.parola == "prezzo")
for che, risposta, attese in (
        ("titoli coi cancelletti", "### MUDEC\n- **Matisse** — fino al 21 febbraio\n- **Verdolini** — fino al 3 marzo, 14 €\n\n### Palazzo Reale\n- **Anselmi** — fino al 4 marzo\n", ["Matisse – MUDEC – 21 febbraio", "Anselmi – Palazzo Reale – 4 marzo"]),
        ("il prezzo sta sulla riga sotto alla cosa", "### MUDEC\n- **Matisse**\n  Fino al 21 febbraio, biglietto 14 €\n- **Verdolini**\n  Fino al 3 marzo\n\n### Palazzo Reale\n- **Anselmi**\n  Fino al 4 marzo, 12 €\n", ["Verdolini – MUDEC – 3 marzo"]),
        ("titoli coi numeri", "1. **Palazzo Reale**\n   - **Matisse** — fino al 21 febbraio\n   - **Anselmi** — 14 €\n2. **MUDEC**\n   - **Verdolini** — fino al 3 marzo\n", ["Matisse – Palazzo Reale – 21 febbraio", "Verdolini – MUDEC – 3 marzo"]),
        ("titoli coi numeri, senza rientro", "1. Palazzo Reale:\n- **Matisse** — fino al 21 febbraio\n- **Anselmi** — 14 €\n2. MUDEC:\n- **Verdolini** — fino al 3 marzo\n", ["Matisse – Palazzo Reale – 21 febbraio", "Verdolini – MUDEC – 3 marzo"]),
        ("le cose coi numeri non sono titoli", "1. **Editors**\n   - **Dove:** Alcatraz\n   - **Prezzo:** 43,70 €\n2. **Sfera Ebbasta**\n   - **Dove:** Unipol Dome\n", ["Sfera Ebbasta"])):
    ver(C.righe_senza(risposta, PREZZO) == attese, che, C.righe_senza(risposta, PREZZO))
print("== le righe sotto a un nome sono i suoi dettagli, o le cose stesse (30/12/2026: «Segreteria Lecce prezzo», «Tel / Lecce prezzo»)")
NUOTO = "- Scuola nuoto bambini dai 4 ai 15 anni, per ogni livello\n- Segreteria: lun–ven 8–13 e 17–20, sabato 8–13:30\n- Tel: 0832 555010 / 328 5550101\n- Aperta dal 31 agosto, corsi che riprendono il 21 settembre 2026"
LIDO, NON_C_E = "- Scuola di sport con due piscine (una da 25 m e una riscaldata per i piccoli)\n- Corsi di gruppo e lezioni private", "\n\n**Quanto costa:** non l'ho trovato online. I prezzi si chiedono in segreteria."
DUE_CENTRI, RIENTRO = ["Centro Nuoto Brambillo", "Lido Verdolini"], lambda t: "\n".join("   " + x for x in t.split("\n"))
for che, risposta, attese in (
        ("due centri, coi loro dettagli", f"**Centro Nuoto Brambillo** (Via dei Tigli 55)\n{NUOTO}\n\n**Lido Verdolini** (ex Piscina Sud)\n{LIDO}{NON_C_E}", DUE_CENTRI),
        ("coi cancelletti", f"### Centro Nuoto Brambillo (Via dei Tigli 55)\n{NUOTO}\n\n### Lido Verdolini\n{LIDO}{NON_C_E}", DUE_CENTRI),
        ("una faccina davanti, e una riga vuota sotto", f"🏊 **Centro Nuoto Brambillo** (Via dei Tigli 55)\n\n{NUOTO}\n\n🏊 **Lido Verdolini** (ex Piscina Sud)\n\n{LIDO}{NON_C_E}", DUE_CENTRI),
        ("voci, e i dettagli piu' rientrati", f"- **Centro Nuoto Brambillo** (Via dei Tigli 55)\n{RIENTRO(NUOTO)}\n- **Lido Verdolini** (ex Piscina Sud)\n{RIENTRO(LIDO)}{NON_C_E}", DUE_CENTRI),
        ("coi numeri, e i dettagli senza rientro", f"1. **Centro Nuoto Brambillo** (Via dei Tigli 55)\n{NUOTO}\n2. **Lido Verdolini** (ex Piscina Sud)\n{LIDO}{NON_C_E}", DUE_CENTRI),
        ("i dettagli col nome in grassetto", "### Centro Nuoto Brambillo\n- **Corsi:** bambini dai 4 anni\n- **Istruttori:** federali\n- **Telefono:** 0832 555010\n\n### Lido Verdolini\n- **Corsi:** gruppo e privati\n- **Indirizzo:** via dei Tigli 3" + NON_C_E, DUE_CENTRI),
        ("uno solo", f"**Centro Nuoto Brambillo** (Via dei Tigli 55)\n{NUOTO}{NON_C_E}", DUE_CENTRI[:1]),
        ("uno solo, dentro a una frase", f"Ho trovato il **Centro Nuoto Brambillo**, in via dei Tigli:\n{NUOTO}{NON_C_E}", DUE_CENTRI[:1]),
        ("il prezzo di uno c'e'", f"**Centro Nuoto Brambillo** (Via dei Tigli 55)\n{NUOTO}\n- Corso mensile: 45 €\n\n**Lido Verdolini** (ex Piscina Sud)\n{LIDO}{NON_C_E}", DUE_CENTRI[1:]),
        ("il prezzo di uno e' accanto al nome", f"**Centro Nuoto Brambillo** – da 45 € al mese\n{NUOTO}\n\n**Lido Verdolini** (ex Piscina Sud)\n{LIDO}{NON_C_E}", DUE_CENTRI[1:]),
        ("solo dettagli, senza un nome", f"Il centro sta in via dei Tigli:\n{NUOTO}{NON_C_E}", []),
        ("recapiti senza etichetta", "**Farmacia Aurora**\n- Via Emilia 5\n- 051 0555222\n\n**Farmacia Verdolini**\n- Piazza Maggiore 1\n- 051 0555333\n", ["Farmacia Aurora", "Farmacia Verdolini"]),
        ("alberghi con le stelle", "**Hotel Verdolini** ⭐⭐⭐\n- 5 minuti dalla stazione\n- Colazione inclusa\n\n**Hotel Tiglio** ⭐⭐⭐⭐\n- Parcheggio in cortile\n- Piscina coperta\n\nI prezzi cambiano.", ["Hotel Verdolini", "Hotel Tiglio"]),
        ("in inglese", "**Lecce Swim Center** (Via dei Tigli 55)\n- Courses for children from 4 to 15\n- Phone: 0832 555010\n\n**Blue Pool** (Via Verdi 3)\n- Group lessons and private classes\n- Open every day\n\nPrices are not listed.", ["Lecce Swim Center", "Blue Pool"]),
        ("il palazzo e le sue mostre", "**Palazzo Reale** — sabato e domenica 10–19:30\n- Matisse e il mare, fino al 21 febbraio\n- Il mondo di Verdolini, fino al 3 marzo\n- Fotografia e città, fino al 30 gennaio\n\nI prezzi non ci sono.",
         ["Matisse e il mare, fino al 21 febbraio", "Il mondo di Verdolini, fino al 3 marzo", "Fotografia e città, fino al 30 gennaio"]),
        ("il palazzo e le sue mostre in grassetto", "**Palazzo Reale** — sabato e domenica 10–19:30\n- **Matisse** — fino al 21 febbraio\n- **Verdolini**\n\nI prezzi non ci sono.", ["Matisse – Palazzo Reale – 21 febbraio", "Verdolini – Palazzo Reale"]),
        ("«vicino alla stazione» e tre alberghi", "**Vicino alla stazione**\n- Hotel Verdolini, 3 stelle\n- B&B Il Faro\n- Albergo Brambillo\n\n**In centro**\n- Hotel Tiglio, 4 stelle\n- Casa Ines\n\nI prezzi non ci sono.", ["Hotel Verdolini, 3 stelle", "B&B Il Faro", "Albergo Brambillo", "Hotel Tiglio, 4 stelle", "Casa Ines"]),
        ("lo stesso, coi numeri", "1. **Vicino alla stazione**\n   - Hotel Verdolini\n   - B&B Il Faro\n2. **In centro**\n   - Hotel Tiglio\n   - Casa Ines\n\nI prezzi non ci sono.", ["Hotel Verdolini", "B&B Il Faro", "Hotel Tiglio", "Casa Ines"]),
        ("il giorno, e che cosa c'e'", "**Sabato 3 gennaio**\n- Mercatino in piazza, ore 10\n- Caccia al tesoro, ore 9\n\n**Domenica 4 gennaio**\n- Mostra di presepi, ore 16\n\nI prezzi non ci sono.", ["Mercatino in piazza, ore 10", "Caccia al tesoro, ore 9", "Mostra di presepi, ore 16"]),
        ("i corsi: «Corso per bambini dai 4 anni» non e' una via", "### Corsi\n- Corso per bambini dai 4 anni\n- Corso per adulti principianti\n\nI prezzi non ci sono.", ["Corso per bambini dai 4 anni", "Corso per adulti principianti"]),
        ("due voci di fila, una col posto accanto", "- **Editors** – Alcatraz\n- Sfera Ebbasta\n- Verdolinis\n\nI prezzi non ci sono.", ["Editors – Alcatraz", "Sfera Ebbasta", "Verdolinis"]),
        ("un elenco di locali, e l'orario di tutti", "- Arsenale\n- Fabrique\n- Orari: dalle 22\n\nI prezzi non ci sono.", ["Arsenale", "Fabrique"])):
    ver(C.righe_senza(risposta, PREZZO) == attese, che, C.righe_senza(risposta, PREZZO))
SITO_NUOTO = "- Nuoto a Lecce (https://nuoto.test): Centro Nuoto Brambillo, via dei Tigli 55, tel. 0832 555010; Lido Verdolini, due piscine"
r, volte = in_chat([], "mia figlia ha 6 anni, trovami un corso di nuoto a Lecce e dimmi quanto costa", [("ricerca_web", {"query": "corso di nuoto bambini Lecce"})], f"**Centro Nuoto Brambillo** (Via dei Tigli 55)\n{NUOTO}\n\n**Lido Verdolini** (ex Piscina Sud)\n{LIDO}{NON_C_E}",
                   trovato=lambda q: "- Centro Nuoto Brambillo, tariffe (https://nuoto.test/tariffe): 48 € al mese" if "Brambillo prezzo" in q else "- Lido Verdolini, listino (https://lido.test): 55 € al mese" if "Verdolini" in q else SITO_NUOTO, poi="Centro Nuoto Brambillo 48 € al mese, Lido Verdolini 55 € al mese.")
ver(IN_CHAT[1:] == ["Centro Nuoto Brambillo Lecce prezzo", "Lido Verdolini Lecce prezzo"] and "48 €" in r["reply"], "la richiesta intera: due centri, due ricerche", (IN_CHAT, r["reply"]))
print("== un prezzo mai letto non conta")
FINTI = "- 3 febbraio – Editors: 43,70 €\n- 5 febbraio – Sfera Ebbasta: circa 55 €\n"
m = manca(CONCERTO, FINTI, letti=("Editors, 3 febbraio, Alcatraz. Biglietti da 43,70 €", "Sfera Ebbasta, 5 febbraio, Unipol Dome."))
ver(m and len(m.ricerche) == 1 and "Sfera Ebbasta" in m.ricerche[0] and "55" not in m.ricerche[0], "«circa 55 €» non sta scritto da nessuna parte: si cerca, e nella ricerca il prezzo non c'e'", m)
ver(manca(CONCERTO, FINTI, letti=("Editors, biglietti da 43,70 €. Sfera Ebbasta, biglietti da 55 €",)) is None, "... se l'ha letto va bene")
print("== un consiglio in fondo all'elenco non e' una cosa trovata")
for f in ("Telefona alle 2-3 più comode per confermare che siano libere", "Alternativa pratica: chiedi in Comune", "Chiama subito la prima, è la più vicina"):
    ver(not C.righe_senza(f"- Sala Verdolini – via dei Tigli, 80 €\n- {f}\n", PREZZO), f, C.righe_senza(f"- Sala Verdolini – via dei Tigli, 80 €\n- {f}\n", PREZZO))

print("== la stessa domanda, scritta per un motore di ricerca")
for chiesto, parola, attesa in (
        (DENT, "telefono", "dentisti a Lecce col numero di telefono"), (MUSEI, "prezzo", "musei di Torino prezzo"), ("mi trovi cinque agriturismi vicino a Siena con la piscina e quanto costano a luglio?", "prezzo", "agriturismi vicino a Siena con la piscina prezzo"),
        ("quando scade il bando per l'affitto dei giovani a Milano?", "scadenza", "bando per l'affitto dei giovani a Milano scadenza"), ("trova due idraulici bravi a Pescara, mi serve il numero", "telefono", "idraulici bravi a Pescara telefono"),
        ("find three vegan restaurants in Bologna with prices", "price", "vegan restaurants in Bologna with prices"), ("trovami il numero verde dell'INPS", "telefono", "numero verde dell'INPS telefono"), ("quali sono i 5 migliori ristoranti di pesce a Napoli?", "", "migliori ristoranti di pesce a Napoli"),
        ("consigliami un telefono sotto i 300 euro", "", "telefono sotto i 300 euro"), ("suggeriscimi tre ristoranti a Lecce", "", "ristoranti a Lecce"), ("ho 2.500 euro da spendere per un portatile, che mi consigli?", "", "portatile 2.500 euro"),
        ("cerco una stanza a Bologna, massimo 400 euro", "", "stanza a Bologna massimo 400 euro"), ("cerco casa", "", "cerco casa"), ("vorrei un regalo per mio nipote, ha 6 anni, gli piacciono i dinosauri, non più di 25 euro", "", "6 anni dinosauri regalo per mio nipote non più di 25 euro"),
        ("quale telefono sotto i 300 euro mi consigli?", "", "telefono sotto i 300 euro"), ("trovami quattro giorni in una spa a Trento", "", "quattro giorni in una spa a Trento"), ("cerca 3 notti a Trento per due persone", "", "3 notti a Trento per due persone")):
    ver(C._in_altri_modi(chiesto, datetime.date(2026, 12, 28), parola)[0] == attesa, f"«{chiesto}»", C._in_altri_modi(chiesto, datetime.date(2026, 12, 28), parola))

print("== il primo trovato non va bene, o dice solo dove guardare: si cerca ancora")
OGGI = datetime.date(2026, 12, 28)
RIST, BANDO2, MOSTRE = "trovami un ristorante aperto lunedì sera a Bologna", "trovami un bando per l'affitto dei giovani a Milano", "quali mostre ci sono a Milano a gennaio?"
for chiesto, risposta, cerca in (
        (RIST, "Ho trovato la Trattoria Verdolini, ma il lunedì è chiusa.", True), (MOSTRE, "C'era la mostra su Verdolini a Palazzo Reale, ma è finita il 20 dicembre.", True), (RIST, "La Trattoria Verdolini il lunedì è chiusa.", True),
        (BANDO2, "Il bando del Comune di Milano è scaduto a ottobre 2026.", True), (BANDO2, "Il bando del Comune di Milano è scaduto il 3 ottobre 2026. Vuoi che ne cerchi altri?", True), ("trovami due biglietti per il concerto di Verdolini", "Il concerto del 2 gennaio 2027 è esaurito.", True),
        ("find a restaurant open on Monday in Bologna", "I found Trattoria Verdolini, but it is closed on Mondays.", True), (MOSTRE, "La mostra di Verdolini non è più in programma.", True),
        ("trovami uno spettacolo per sabato", "Lo spettacolo di sabato all'Arena Verdolini è esaurito. Puoi controllare sul sito se si liberano posti.", True),
        (BANDO2, "Quello di Valfresca è scaduto il 10 settembre 2026, quello di Ferrarola scade il 14 gennaio 2027.", False), (RIST, "La Trattoria Verdolini il lunedì è chiusa, ma la Volpe Blu è aperta fino alle 23.", False),
        (RIST, "La Trattoria Verdolini è chiusa. In alternativa c'è la Volpe Blu, in via Roma 3.", False), (RIST, "Il lunedì sono aperti: Volpe Blu, via Roma 3; Il Faro, via Verdi 8.", False), (RIST, "Osteria del Faro, via Verdi 8, aperta il lunedì dalle 19.", False),
        (MOSTRE, "A gennaio ci sono la mostra su Verdolini a Palazzo Reale e quella sui faraoni; la mostra sui treni è finita.", False), ("il museo Verdolini è aperto domani?", "No, il lunedì è chiuso.", False), ("quando finisce la mostra di Verdolini?", "È finita il 20 dicembre.", False),
        (BANDO2, "Il bando di Milano è scaduto. Quello di Monza è aperto fino al 30 gennaio 2027.", False), ("trovami la data di fine della guerra dei Verdolini", "La guerra è finita nel 1648.", False), (RIST, "La Trattoria Verdolini è chiusa il lunedì, riapre martedì alle 19.", False),
        ("cerca se il negozio Verdolini è ancora aperto", "No, il negozio Verdolini è chiuso dal 2024.", False)):
    ver(bool(C._il_primo_e_chiuso(chiesto, risposta, OGGI)) == cerca, f"{'chiuso, si cerca ancora' if cerca else 'va bene cosi'}: «{risposta}»")
for chiesto, risposta, cerca in (
        ("che film danno stasera a Como?", "Per i film di stasera ti basta aprire MYmovies e scegliere Como.", True), ("trovami un concerto a Milano a gennaio", "Dai un'occhiata a TicketOne: trovi tutte le date di gennaio.", True),
        ("a che ora chiude la biblioteca Verdolini?", "Per gli orari aggiornati visita il sito della biblioteca.", True), ("quanto costa il treno Bari Lecce?", "Puoi controllare il prezzo sul sito di Trenitalia.", True), ("trovami le recensioni del ristorante Verdolini", "Ho trovato qualche elenco generico. Se vuoi cerco le recensioni.", True),
        ("che cosa posso guardare stasera?", "Stasera puoi guardare Perfetti sconosciuti su Netflix.", False), ("su che sito trovo i film di stasera?", "Li trovi su MYmovies.", False), ("dove trovo gli orari del bus?", "Gli orari li trovi sul sito di Tper.", False),
        ("cerca come si pulisce il forno", "Puoi aprire lo sportello e passare aceto e bicarbonato.", False), ("trovami un ristorante a Bologna", "Osteria del Faro, in centro. Puoi controllare il menu sul loro sito.", False),
        ("a che ora chiude la biblioteca?", "Chiude alle 19. Puoi controllare sul sito eventuali chiusure straordinarie.", False), ("quanto costa il treno?", "Il biglietto costa 12 euro: puoi cercarlo su Trenitalia.", False)):
    ver(bool(C._solo_dove(chiesto, risposta)) == cerca, f"{'dice solo dove' if cerca else 'e una risposta'}: «{risposta}»")

print("== «vuoi che cerchi meglio?»: si cerca, senza chiedere, e una volta sola")
for frase, si in (("Non ho trovato i prezzi. Vuoi che provi una ricerca più mirata sui siti di biglietti?", True), ("Se vuoi, cerco sui siti ufficiali.", True), ("I couldn't find it. Would you like me to search the official sites?", True), ("Il concerto è il 3 febbraio. Vuoi che lo metta in agenda?", False), ("Costa 43,70 €.", False)):
    s = stato(CONCERTO, cercato_a_vuoto=True)
    detto = C.si_offre(s, frase)
    ver(bool(detto) == si and (not si or not C.si_offre(s, frase)), f"«{frase}»", detto)
ver(not C.si_offre(stato(CONCERTO), "Vuoi che cerchi meglio?"), "se le sue ricerche non sono andate a vuoto ci pensa un'altra regola")

print("== il nome della cosa, senza il resto")
for riga, nome in (("Verde Vecchia Bologna, che si trova nella stazione di servizio", "Verde Vecchia Bologna"), ("Dr. Mario Verdolini, dentista a Lecce", "Dr. Mario Verdolini, dentista a Lecce"), ("È di turno la **Farmacia Verdolini**, in centro", "**Farmacia Verdolini**, in centro")):
    ver(C._dal_nome(riga) == nome, f"«{riga}»", C._dal_nome(riga))

print("== telefoni e indirizzi detti a memoria (29/12/2026)")
TURNO = "La fonte più affidabile è questa:\n\n**Farmacia Comunale Centrale di Bologna**\nPiazza Verdolini, 2/a\n📞 051 0555189\nOrario notturno: 22:00 – 08:00"
ZONA = [("user", "che farmacia di turno c'è stasera a Bologna?"), ("assistant", "In quale zona ti serve?")]


def in_una_chat(q, detti=(), letti=(), **k):
    return {"chiesto": q, "user_message": q, "modo": "auto", "nomi_attivi": {"ricerca_web", "leggi_pagina_web"}, "detti_prima": list(detti), "letto_web": bool(letti),
            "messages": [{"role": "system", "content": "Sei Jack."}, *({"role": a, "content": b} for a, b in detti), {"role": "user", "content": q}, *({"role": "tool", "content": t} for t in letti)],
            "quaderno": types.SimpleNamespace(passi=[["ricerca_web(query=x)", True, "Nessun risultato"]] if letti else []), **k}


for cerca, q, detti, letti, risposta in (
        (1, "zona centro", ZONA, (), TURNO), (1, "zona centro", ZONA, ("Nessun risultato.",), TURNO), (1, ZONA[0][1], (), ("Nessun risultato.",), TURNO), (1, ZONA[0][1], (), (), TURNO),
        (0, ZONA[0][1], (), ("Farmacia Comunale, Piazza Verdolini 2/a Bologna, tel. 0510555189",), TURNO), (1, "mi dai il numero del dentista Verdolini di Lecce?", (), (), "Il numero è 0832 555456."),
        (0, "scrivimi una lettera per il dentista Verdolini con il mio indirizzo", (), (), "Gentile dottore, abito in via Roma 3, tel. 0832 555456."),
        (0, "mi dai il numero del dentista Verdolini di Lecce?", [("user", "il mio dentista è Verdolini, 0832 555456"), ("assistant", "Segnato.")], (), "Il numero è 0832 555456."),
        (0, "correggi questa frase: chiamatemi allo 0832 555456", (), (), "Chiamatemi allo 0832 555456."), (0, "dammi un numero di telefono finto per un esempio", (), (), "Puoi usare 0832 555456."), (0, "quanto fa 0832 per 555456?", (), (), "Fa 462139392."),
        (1, "dove si trova il ristorante Verdolini a Bologna?", (), (), "Si trova in Via Saragozza 132, a Bologna."), (0, "dove si trova il ristorante Verdolini a Bologna?", (), ("Ristorante Verdolini - via Saragozza, 132 - 40135 Bologna",), "Si trova in Via Saragozza 132, a Bologna."),
        (0, "a che ora apre la posta?", (), ("Aperta 8:20-19:05",), "Apre alle 8:20. Per informazioni 803 160."), (0, "crea un documento con i miei recapiti", (), (), "Fatto: via Roma 3, 0832 555456.")):
    s = in_una_chat(q, detti, letti)
    m = C.che_cosa(s, risposta)
    ver(bool(m) == bool(cerca), f"{'si cerca' if cerca else 'va bene cosi'}: «{q[:60]}» -> {risposta[:50]!r}", m and m.ricerche)
    s.update(cercato_da_capo=True, cercato_ancora=True)   # cercato, e non si e' trovato niente
    dopo = C.dillo(s, risposta)
    ver((C.NOTA[:30] in dopo) == bool(cerca) and dopo.startswith(risposta), f"... e se non si trova, {'chi legge lo sa' if cerca else 'nessuna nota'}", dopo)
ver("farmacia" in C.che_cosa(in_una_chat("zona centro", ZONA), TURNO).ricerche[0] and "Bologna" in C.che_cosa(in_una_chat("zona centro", ZONA), TURNO).ricerche[0], "«zona centro»: si cerca la farmacia di prima, a Bologna", C.che_cosa(in_una_chat("zona centro", ZONA), TURNO).ricerche)
SUO = "Ecco: Studio Verdolini, via Roma 3, tel. 0832 555456."
for q, si in (("fammi un biglietto da visita col mio indirizzo", 0), ("metti il mio numero nella firma", 0), ("prepara una scheda contatto per Verdolini con telefono", 0), ("aggiungi l'indirizzo del dentista alla rubrica", 0), ("fammi la firma per le mail con telefono e indirizzo", 0), ("qual è il mio numero di telefono?", 0),
              ("trovami l'indirizzo dell'idraulico più vicino a Lecce", 1), ("fammi una tabella con le farmacie di Lecce e il loro telefono", 1), ("mi serve il telefono di un fabbro a Lecce, adesso", 1), ("dove si trova l'ufficio anagrafe di Lecce?", 1), ("what is the phone number of the Verdolini hotel in Lecce?", 1), ("un ristorante buono a Lecce?", 1),
              ("scrivimi una storia ambientata in un ristorante di Lecce", 0), ("inventa un ristorante di Lecce con indirizzo e telefono", 0)):
    ver(bool(C.che_cosa(in_una_chat(q), SUO)) == bool(si), f"{'si cerca' if si else 'e roba sua'}: «{q}»")
for nome, k in (("a voce", {"vocale": True}), ("una cosa privata", {"privata": True}), ("un documento", {"documenti_letti": {"a.pdf": "x"}}), ("una foto", {"con_foto": True}), ("un allegato", {"con_allegati": True})):
    s = in_una_chat("un ristorante buono a Lecce?", cercato_da_capo=True, cercato_ancora=True, **k)
    ver(C.dillo(s, SUO) == SUO, f"nessuna nota: {nome}", C.dillo(s, SUO))

print("== recapiti mai letti, anche quando non li ha chiesti; e quelli di esempio (30/12/2026)")
MUSEO, VISITA = "Museo Verdolini Bari: 10:00-18:30; tel. 080 5551234, Via Roma, n. 12", "Centro medico Verdolini: visita dermatologica 95 €, prenotazioni 081 5551234"
for segna, q, letto, risposta in (
        (1, "come si contatta il museo Verdolini di Bari?", MUSEO, "Chiama lo 080 5551234 o scrivi a info@museoverdolinibari.it."), (0, "come si contatta il museo Verdolini di Bari?", MUSEO + ", info [at] museoverdolinibari.it", "Chiama lo 080 5551234 o scrivi a info@museoverdolinibari.it."),
        (1, "quanto costa la visita dermatologica al centro Verdolini?", VISITA, "La visita costa 95 €. Per prenotare: 081 5554321."), (0, "quanto costa la visita dermatologica al centro Verdolini?", VISITA, "La visita costa 95 €. Per prenotare chiama lo 081/555 12 34."),
        (1, "qual è la mail del comune di Verdolino?", "Comune di Verdolino, piazza Garibaldi 1", "La mail è protocollo@comune.verdolino.it."), (0, "qual è la mail del comune di Verdolino?", "Comune di Verdolino, protocollo(at)comune.verdolino.it", "La mail è protocollo@comune.verdolino.it."),
        (1, "a che indirizzo mail scrivo per il rimborso di Verdolini TV?", "Rimborsi Verdolini TV: si chiedono dal modulo online", "Scrivi a rimborsi@verdolinitv.it."), (0, "a chi scrivo per il rimborso di Verdolini TV?", "Rimborsi Verdolini TV: rimborsi@verdolinitv.it", "Scrivi a rimborsi@verdolinitv.it."),
        (0, "dove si trova il museo Verdolini di Bari?", MUSEO, "In via Roma 12, a Bari."), (0, "quanto costa il corso di yoga alla palestra Aurora di Lecce?", "Palestra Aurora Lecce: yoga 55 € al mese", "Il corso costa 55 € al mese. Prenota in segreteria, 09.00-13.00 e 15.00-19.00."),
        (0, "come scrivo una mail formale?", "Come scrivere una mail formale: oggetto, saluto, corpo", "Metti l'oggetto, poi il saluto. Esempio di mittente: nome.cognome@azienda.it."), (0, "come creo un indirizzo gmail?", "Vai su accounts.google.com", "Premi «Crea account» e scegli il nome, per esempio mario.verdolini@gmail.com."),
        (0, "scrivi una mail al dentista per spostare la visita", "Dentista Verdolini", "Buongiorno, chiedo di spostare la visita. Potete scrivermi a ines@verdolini.it."), (0, "la mia mail è ines@verdolini.it, come la proteggo?", "Metti la verifica in due passaggi", "Attiva la verifica in due passaggi su ines@verdolini.it. Non scrivere la password a nessuno.")):
    s = in_una_chat(q, (), (letto,), cercato_da_capo=True, cercato_ancora=True)
    ver((C.NOTA[:30] in C.dillo(s, risposta)) == bool(segna) and bool(C.recapiti(s, risposta)) == bool(segna), f"{'segnato' if segna else 'va bene'}: «{q[:50]}» -> {risposta[:60]!r}", C.dillo(s, risposta))

print("== richieste intere, in chat")
oggi_e(2026, 12, 29)
r, volte = in_chat([], "mi dai il numero del dentista Verdolini di Lecce?", "Il numero è 0832 555014.", trovato="- Studio Verdolini Lecce (https://dentista.test): via Roma 3, tel. 0832 555999", poi="Il numero è 0832 555999.")
ver(r["reply"] == "Il numero è 0832 555999." and IN_CHAT, "il numero a memoria: cerca e dice quello vero", (r["reply"], IN_CHAT))
r, volte = in_chat([], "trovami un ristorante a Lecce col telefono", "Prova il Ristorante Aurora, tel. 0832 555014.", trovato="", poi="Prova il Ristorante Aurora, tel. 0832 555014.")
ver(C.NOTA[:30] in r["reply"] and "0832 555014" in r["reply"], "se non si trova niente e l'AI insiste, chi legge lo sa", r["reply"])
# «Col telefono» lo faceva sembrare un testo da scrivere, e il numero del ristorante, letto davvero, diventava «[il tuo numero]» (30/12/2026)
AURORA = "Prova il Ristorante Aurora, via Roma 3, tel. 0832 555999."
r, volte = in_chat([], "trovami un ristorante a Lecce col telefono", AURORA, trovato="- Ristorante Aurora Lecce (https://aurora.test): via Roma 3, tel. 0832 555999, aperto a cena", poi=AURORA)
ver(r["reply"] == AURORA, "il telefono letto sul web resta quello", r["reply"])
r, volte = in_chat([], "scrivimi un annuncio per vendere la bici, 80 euro", "Vendo bici a 80 euro. Chiamami al 333 5550134.", trovato="", poi="Vendo bici a 80 euro. Chiamami al 333 5550134.")
ver("333 5550134" not in r["reply"], "nell'annuncio da scrivere, invece, un numero che non ha detto non resta", r["reply"])
# L'app ha cercato ancora, la pagina ha un posto solo, e l'AI ridice quello a memoria: prima glielo si fa rifare, e se insiste chi legge lo sa (30/12/2026)
VERA = "- Farmacie di Lecce (https://farmacie.test): Farmacia Sole, via Lecce 3, tel. 0832 555999"
A_MEMORIA = "Il più vicino è il Centro Azzurro, in via Roma 12, tel. 0832 555014."
for q in ("che farmacia è aperta adesso a Lecce?", "mi trovi una farmacia a Lecce col telefono?", "dove si trova la farmacia comunale di Lecce?"):
    r, volte = in_chat([], q, A_MEMORIA, A_MEMORIA, trovato=VERA, poi="È la Farmacia Sole, in via Lecce 3 (tel. 0832 555999).")
    ver("Farmacia Sole" in r["reply"] and "0832 555014" not in r["reply"] and C.NOTA[:30] not in r["reply"], f"il telefono a memoria si rifa': {q}", (r["reply"], IN_CHAT))
    r, volte = in_chat([], q, A_MEMORIA, trovato=VERA, poi=A_MEMORIA)
    ver(r["reply"].startswith(A_MEMORIA) and C.NOTA[:30] in r["reply"] and "0832 555014" in r["reply"].split(C.NOTA[:30])[1], f"... e se insiste, sotto c'e' scritto: {q}", r["reply"])
    ver(len(volte) <= 5, f"... senza girare a vuoto: {q}", len(volte))
    r, volte = in_chat([], q, "È la Farmacia Sole, in via Lecce 3 (tel. 0832 555999).", trovato=VERA)
    ver(C.NOTA[:30] not in r["reply"] and "Controllo automatico" not in str(volte), f"... quello letto non si tocca: {q}", r["reply"])
for detto, nome in (("Ho cercato online: il primo è il Centro Azzurro, in via Roma 12, tel. 080 5551234.", "Centro Azzurro"), ("Ecco la più vicina: Farmacia Sole, via Lecce 3.", "Farmacia Sole"), ("La migliore è la Pizzeria Aurora, in via Roma 2.", "Pizzeria Aurora"), ("Farmacia Sole – via Lecce 3", "Farmacia Sole"),
                    ("Il più vicino è il Centro Azzurro, in via Roma 12", "Centro Azzurro"), ("The best is the Verdolini Hotel, in Roma street", "Verdolini Hotel"), ("La Prima Classe, via Lecce 4", "La Prima Classe"), ("Il primo", "Il primo")):
    ver(C._per_una_riga(detto, "indirizzo telefono", "Lecce", "2026").startswith(nome), f"il nome in quella riga: {detto}", C._per_una_riga(detto, "indirizzo telefono", "Lecce", "2026"))
# La stessa ricerca, che l'app ha gia' fatto prima che l'AI parlasse, non si rifa'
r, volte = in_chat([], "che farmacia è aperta adesso a Lecce?", "Non ho trovato una farmacia aperta adesso.", trovato=VERA, poi="È la Farmacia Sole, in via Lecce 3 (tel. 0832 555999).")
ver(len({q.lower() for q in IN_CHAT}) == len(IN_CHAT), "mai due volte la stessa ricerca", IN_CHAT)
r, volte = in_chat([{"role": a, "content": b} for a, b in ZONA], "zona centro", "Ho riprovato la ricerca, ma il motore non risponde.\n\n**Farmacia Comunale Centrale**, piazza Verdolini 2, tel. 051 0555981",
                   trovato="- Farmacie di turno a Bologna (https://turni.test): stanotte Farmacia Aurora, via Emilia 5, 051 0555222", poi="Di turno c'è la Farmacia Aurora, via Emilia 5, 051 0555222.")
ver("Aurora" in r["reply"] and "0555981" not in r["reply"] and any("farmacia" in q.lower() and "bologna" in q.lower() for q in IN_CHAT), "«zona centro»: la farmacia inventata lascia il posto a quella vera", (r["reply"], IN_CHAT))

print("== in un lavoro a tappe (30/12/2026): queste ricerche erano spente in tutte")
A_TAPPE = {"tappe": {"tutte": [{"fai": "a"}, {"fai": "b"}], "ora": 1}, "richiesta_intera": "trovami due dentisti a Lecce, trovami un concerto a Milano a febbraio e dimmi quanto costano i biglietti, e poi rinomina le foto per data"}
m = C.che_cosa(stato(CONCERTO, **A_TAPPE), TAB + "I prezzi li trovi su TicketOne.")
ver(m and len(m.ricerche) == 3 and "Editors" in m.ricerche[0] and not any(x in q for q in m.ricerche for x in ("Lecce", "dentist", "foto")), "la tappa vuole i prezzi: li cerca, con le parole di quella tappa e basta", m)
ver(C.che_cosa(stato("rinomina le foto per data", **A_TAPPE), TAB + "I prezzi li trovi su TicketOne.") is None, "una tappa dove c'e' da fare non aspetta un dato")
ver("dentisti" not in C.nota(stato(CONCERTO, **A_TAPPE), m) and "dentisti" not in C.altri_modi(stato(CONCERTO, **A_TAPPE))[0]["content"], "e all'AI si ridice solo quella")
s = stato(CONCERTO, cercato_a_vuoto=True, **A_TAPPE)
ver(bool(C.si_offre(s, "Vuoi che provi una ricerca più mirata?")) and s["richiesta_intera"] == A_TAPPE["richiesta_intera"], "si offre di cercare: la fa, e la richiesta intera resta al suo posto", s)


def a_pezzi(messaggi, strumenti):
    """Un'AI che a ogni tappa cerca una volta sola, e i dati li lascia a lui."""
    da = next((k for k in range(len(messaggi) - 1, -1, -1) if messaggi[k].get("role") == "user" and "[Nota dell'app: tappe." in str(messaggi[k]["content"])), 0)
    tappa, lette = str(messaggi[da]["content"]).split("[Nota dell'app")[0], [str(m["content"]) for m in messaggi[da + 1:] if m.get("role") == "tool"]
    if "foto" in tappa or not strumenti:
        return "Ho guardato le foto."
    if not lette:
        return [("ricerca_web", {"query": "concerti Milano" if "concerto" in tappa else "dentisti Lecce"})]
    if any("bigl.test" in x for x in lette):
        return "Editors 21 €, Sfera Ebbasta 22 €." if "concerto" in tappa else "Studio Brambillo 0832 555003, Studio Verdolini 0832 555004."
    return "- 3 febbraio – Editors, Alcatraz\n- 5 febbraio – Sfera Ebbasta, Unipol Dome\n\nI prezzi li trovi su TicketOne." if "concerto" in tappa else "- Studio Brambillo\n- Studio Verdolini\n\nI numeri di telefono li trovi su PagineGialle."


# «Si consiglia di arrivare presto» e' un consiglio, non una sala senza prezzo (AI vera, 30/12/2026)
for f in ("Si consiglia di chiamare prima per sapere se c'è posto", "Vi raccomandiamo di arrivare con un documento valido", "Ti suggerisco di prenotare almeno un mese prima", "Si ricorda che il lunedì è chiuso"):
    ver(not C.righe_senza(f"- Sala Verdolini – via dei Tigli, 80 €\n- {f}\n", PREZZO), f"un consiglio non è una cosa trovata: {f}", C.righe_senza(f"- Sala Verdolini – via dei Tigli, 80 €\n- {f}\n", PREZZO))
# «Partywoo Lecce prezzo» non dice quanto costa una sala: è un sito dove si cerca. «Le ville fuori città costano di più» è una frase (AI vera, 30/12/2026)
SITI = ("- **Partywoo** – sezione sale feste a Lecce: foto, recensioni e preventivi gratuiti dai proprietari\n- **GuidaLocation** – 5 locali per feste a Lecce, con confronto capienza e preventivi\n- **Area.events** – ville e locali nel Salento\n"
        "- **Solo affitto sala**: 200–400 € a serata\n- Le ville e agriturismi fuori città costano di più, ma includono il parcheggio\n- Il sabato sera conviene prenotare prima\n- Subito.it")
ver(C.righe_senza(SITI, PREZZO) == [], "di un sito dove si cerca, e di una frase, il prezzo non si va a cercare", C.righe_senza(SITI, PREZZO))
ver(C.righe_senza("**Dove cercare sale a Lecce**\n- **Verdolandia** – sale e ville\n- **Trovasala** – locali per feste\n", PREZZO) == [], "nemmeno sotto «Dove cercare»")
VERE = "- **Villa Verdolini** – 80 posti, giardino\n- **Immobiliare Verdolini** – sale in affitto\n- **Area 51** – sala con musica\n- La Taverna di Roberto è in via Roma\n- Subito dopo il ponte, la trattoria Verdolini"
ver(len(C.righe_senza(VERE, PREZZO)) == 5, "le sale, le agenzie e i ristoranti sì", C.righe_senza(VERE, PREZZO))
ver(len(C.righe_senza("- **Amazon Prime** – film e spedizioni\n- **Netflix** – film e serie\n", PREZZO, chiesto="quanto costa amazon prime?")) == 2, "e un sito, se è lui la cosa che vuole")
ver([x.split(" – ")[0] for x in C.righe_senza("- Sala Verdolini – via dei Tigli, 80 €\n- Sala Consiglio – via Roma\n", PREZZO)] == ["Sala Consiglio"], "ma una sala che si chiama cosi' sì", C.righe_senza("- Sala Verdolini – via dei Tigli, 80 €\n- Sala Consiglio – via Roma\n", PREZZO))
# Il sito del Comune non risponde, e Jack mandava lui a guardarci: le stesse date stavano in altre pagine gia' trovate (AI vera, 30/12/2026). Anche a «come si fa».
TARI, DATE_TARI = "come si paga la TARI a Bari e quando scade?", "Le rate scadono il 30 settembre, il 30 novembre e il 31 gennaio, e si pagano con PagoPA."
ARRESO = ("Il sito del Comune di Bari non risponde al momento, quindi non posso confermarti le date con certezza. Di solito si paga in quattro rate, con PagoPA o bollettino.\n\n"
          "Per avere le date esatte ti consiglio di andare direttamente su comune.bari.it, oppure di contattare l'ufficio tributi.")
TROVATE = "- TARI 2026 a Bari, le scadenze: rate entro il 30 settembre, il 30 novembre e il 31 gennaio, con PagoPA (https://www.verdolini-notizie.test/tari-bari)"
IN_CHAT.clear()
r, volte = in_chat([], TARI, [("ricerca_web", {"query": "TARI Bari scadenza"})], ARRESO, DATE_TARI, trovato=TROVATE)
ver("30 novembre" in r["reply"] and "ti consiglio di andare" not in r["reply"] and len(IN_CHAT) >= 2, "un sito che non risponde: l'app cerca ancora, e la risposta ha le date", (r["reply"], IN_CHAT))
# «Per sapere come si paga ti conviene controllare il sito del Comune»: era la meta' della domanda, e il sito rispondeva (AI vera, 31/12/2026)
LASCIATO = ("La prima rata della TARI 2026 scade il **30 settembre 2026**.\n\nPer sapere come si paga (bollettino, PagoPA, sportelli) e se ci sono altre rate, ti conviene comunque controllare direttamente l'avviso che arriva a casa "
            "o il sito del Comune di Bari, perché le modalità cambiano di anno in anno.")
IN_CHAT.clear()
r, volte = in_chat([], TARI, [("ricerca_web", {"query": "TARI Bari scadenza"})], LASCIATO, DATE_TARI, trovato=TROVATE)
ver("PagoPA" in r["reply"] and "ti conviene" not in r["reply"] and any("come si paga" in q for q in IN_CHAT), "quello che ha chiesto lui non glielo fa guardare: l'app lo cerca", (r["reply"], IN_CHAT))
for chiesto, risposta, che in ((TARI, LASCIATO, "come si paga"), ("quando scade la TARI a Bari e come si paga?", LASCIATO, "come si paga"), (TARI, f"{DATE_TARI} Per sapere quanto paghi tu, controlla l'avviso che ti arriva a casa.", ""), (TARI, DATE_TARI, ""),
                               ("quanto costa un idraulico a Lecce?", "Di solito 40-60 € l'ora. Per sapere quanto costa il tuo lavoro, chiama per un preventivo.", ""), ("che cos'è la TARI?", LASCIATO, "")):
    ver(C._lo_lascia_a_lui(chiesto, risposta) == che, f"{'la lascia a lui' if che else 'non gli lascia niente'}: «{chiesto}» — {risposta[:50]!r}", C._lo_lascia_a_lui(chiesto, risposta))
for giusta in (DATE_TARI, "Le rate scadono il 30 settembre e il 30 novembre. Il sito del Comune adesso non si apre, ma le stesse date le dà anche verdolini-notizie.test.", "Si paga con PagoPA entro il 30 novembre. Consulta il sito del Comune per il modulo."):
    IN_CHAT.clear()
    r, volte = in_chat([], TARI, [("ricerca_web", {"query": "TARI Bari scadenza"})], giusta, "ALTRA", trovato=TROVATE)
    ver(r["reply"] == giusta, f"una spiegazione con le date resta: «{giusta[:60]}»", (r["reply"], [str(m[-1].get("content"))[:300] for m in volte[2:]]))


R.ricerca_profonda.subito, R.ricerca_profonda.col_dato = subito, col_dato
CERCATE.clear()
r, v = jack(Sito(), "1. trovami un concerto a Milano a febbraio e dimmi quanto costano i biglietti\n2. trovami due dentisti a Lecce col numero di telefono\n3. guarda le foto della cartella Foto", a_pezzi)
ver(len(CERCATE) == 4 and "22 €" in r["reply"] and "0832 555004" in r["reply"] and "TicketOne" not in r["reply"] and "PagineGialle" not in r["reply"], "richiesta intera: ogni tappa ha le sue ricerche, anche la seconda", (CERCATE, r["reply"]))
oggi_e()

# un numero inventato fra parentesi, «(0832 111111»: alla nota ne arrivava mezza (31/12/2026)
oggi_e(2026, 12, 31, 12)
IN_CHAT.clear()
r, volte = in_chat([], "un idraulico a Lecce", "Puoi chiamare **Aurora Impianti** (0832 111111) o **Onda** (tel. 333 1234567).", "Aurora Impianti e Onda sono a Lecce.", trovato="RISULTATI: idraulici a Lecce. Aurora Impianti, in Via del Molo. Onda, in Via Salsedine. (https://ditte.test/lecce)")
note = "\n".join(str(m[-1].get("content")) for m in volte[1:])
ver("0832 111111" in note and "«(0832" not in note and "(0832 111111," not in note, "alla nota arriva il numero, senza la parentesi aperta", note[:900])

esci()
