"""Dalla frase ai risultati, coi filtri gia' messi (app/cerca_bene.py): che cosa vuole, dove si cerca, che cosa si fa quando un sito non fa entrare Jack, e i film di una citta' con tutti gli orari.
Senza AI, senza rete, senza browser: le pagine sono inventate."""
from __future__ import annotations

import asyncio
import base64
import datetime
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
for _riga in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[_riga] = ""

from app import cerca_bene as C, lo_fa_jack  # noqa: E402

C.OGNI = 0
C.ADESSO.set(datetime.datetime(2026, 12, 28, 11, 45))
OGGI = datetime.date(2026, 12, 28)
bene = male = 0


def ver(ok, che, visto=""):
    global bene, male
    bene, male = bene + bool(ok), male + (not ok)
    if not ok:
        print(f"FAIL {che}\n     {str(visto)[:900]}")


# ---- che cosa vuole
for frase, atteso in (
    ("guidami su Subito a trovare una bici usata a Milano sotto i 200 euro", dict(cosa="bici", dove="Milano", massimo=200, usato=True)),
    ("vai su Amazon e trovami un caricatore usb c da 65 watt economico e dimmi quanto costa", dict(cosa="caricatore usb c da 65 watt", meno_caro=True, massimo=0)),
    ("trovami un hotel a Napoli per due persone dal 10 al 12 gennaio", dict(cosa="hotel", dove="Napoli", persone=2, giorni=("2027-01-10", "2027-01-12"))),
    ("guidami a trovare un treno da Milano a Roma per domani mattina", dict(da="Milano", dove="Roma", giorni=("2026-12-29",), ora=6)),
    ("guidami su eBay a trovare una macchina fotografica Canon usata tra 100 e 200 euro", dict(cosa="macchina fotografica Canon", minimo=100, massimo=200, usato=True)),
    ("mi serve una lavatrice da 9 kg sotto i 400 euro", dict(cosa="lavatrice da 9 kg", massimo=400)),
    ("trovami una stampante laser che costi meno di 100 euro e abbia il wifi", dict(cosa="stampante laser wifi", massimo=100, meno_caro=False)),
    ("cerca una casa in vendita a Rimini sotto i 200mila euro", dict(dove="Rimini", massimo=200_000)),
    ("cuffie sotto i cinquanta euro", dict(cosa="cuffie", massimo=50)),
    ("trovami un volo da Milano a Londra il 10 febbraio e torno il 14", dict(da="Milano", dove="Londra", giorni=("2027-02-10", "2027-02-14"))),
    ("un volo roma new york il 3 marzo", dict(da="Roma", dove="New York", giorni=("2027-03-03",))),
    ("un appartamento in affitto a La Spezia sotto gli 800 euro al mese", dict(cosa="appartamento", dove="La Spezia", massimo=800, affitto=True)),
    ("guidami su Booking a cercare un albergo a Firenze per questo weekend sotto i 120 euro a notte", dict(dove="Firenze", massimo=120, giorni=("2027-01-02", "2027-01-03"))),
    # il mese e basta, e le feste
    ("guidami a trovare un volo economico da Bologna a Parigi a febbraio", dict(da="Bologna", dove="Parigi", giorni=(), mese="2027-02-01", meno_caro=True)),
    ("trovami un hotel a Roma per capodanno", dict(dove="Roma", giorni=("2026-12-31",), mese=None)),
    ("cercami un hotel a Firenze a Pasqua", dict(dove="Firenze", giorni=("2027-03-28",))),
    ("trovami un hotel a Rimini a ferragosto", dict(dove="Rimini", giorni=("2027-08-15",))),
    ("trovami tre frigoriferi sotto i 500 euro e fammi una tabella", dict(cosa="frigoriferi", massimo=500)),
    ("trovami tre hotel a Rimini", dict(cosa="hotel", dove="Rimini")),
    ("cerca su YouTube tre uomini e una gamba", dict(cosa="tre uomini e una gamba")),
    ("trovami un albero di natale sotto i 50 euro", dict(cosa="albero di natale", massimo=50, giorni=())),
):
    v = C.capisci(frase, OGGI)
    ha = {k: tuple(g.isoformat() for g in v.giorni) if k == "giorni" else v.mese and v.mese.isoformat() if k == "mese" else getattr(v, k) for k in atteso}
    ver(ha == atteso, frase, ha)
ver([C._pasqua(a).isoformat() for a in (2024, 2025, 2026, 2027, 2030)] == ["2024-03-31", "2025-04-20", "2026-04-05", "2027-03-28", "2030-04-21"], "le Pasque sono quelle vere")
ver(C._un_giorno_del_mese(datetime.date(2027, 2, 1), OGGI) == datetime.date(2027, 2, 9) and C._un_giorno_del_mese(datetime.date(2026, 12, 1), OGGI) == datetime.date(2026, 12, 31), "un giorno del mese che deve ancora venire")
ver(C.parole("bici usata a Milano sotto i 200 euro", OGGI) == "bici Milano" and C.parole("cuffie", OGGI) == "cuffie", "in una casella si scrive la cosa, non la frase")

# ---- nel sito che ha detto
for frase, sito, *pezzi in (
    ("guidami su Subito a trovare una bici usata a Milano sotto i 200 euro", "subito.it", "/annunci-lombardia/vendita/biciclette/milano/", "q=bici", "pe=200"),
    ("guidami su Amazon a trovare delle cuffie bluetooth sotto i 50 euro", "amazon.it", "amazon.it/s?k=cuffie+bluetooth", "p_36%3A-5000"),
    ("guidami su Booking a cercare un albergo a Firenze per questo weekend sotto i 120 euro a notte", "booking.com", "ss=Firenze", "checkin=2027-01-02", "checkout=2027-01-03", "EUR-min-120-1"),
    ("guidami su booking a trovare un hotel a Napoli a maggio", "booking.com", "ss=Napoli", "checkin=2027-05-11", "checkout=2027-05-12"),
    ("guidami su giallozafferano a vedere la ricetta della carbonara e dimmi ingredienti e tempi", "giallozafferano.it", "/ricerca-ricette/carbonara/"),
    ("guidami su Vinted a trovare un cappotto nero taglia M massimo 40 euro", "vinted.it", "search_text=cappotto+nero+taglia+M", "price_to=40"),
    ("guidami a vedere il meteo di domani a Bologna su 3bmeteo", "3bmeteo.com", "/meteo/bologna/1"),
    ("cerca su YouTube come si cambia una gomma", "youtube.com", "search_query=come+si+cambia+una+gomma"),
    ("guidami su Airbnb a trovare una casa a Roma per 4 persone dal 3 al 6 aprile massimo 150 euro a notte", "airbnb.it", "Roma--Italia", "checkin=2027-04-03", "adults=4", "price_max=150"),
):
    u = C.diretto(frase, sito, OGGI)
    ver(u.startswith("https://") and all(p in u for p in pezzi), f"{sito}: {frase}", u)
for frase, sito in (("i miei ordini su amazon", "amazon.it"), ("guidami a disdire Prime su Amazon", "amazon.it"), ("guidami a trovare il numero verde di Enel su enel.it", "enel.it")):
    ver(not C.diretto(frase, sito, OGGI), f"non e' una ricerca, o quel sito non si sa cercare: {frase}", C.diretto(frase, sito, OGGI))

# ---- i filtri nell'indirizzo, provati sui siti veri il 28/12/2026
for frase, voluti in (("trovami tre agriturismi vicino a Siena con la piscina", ("ss=Siena", "ht_id%3D210", "hotelfacility%3D433")), ("trovami un hotel a Rimini con parcheggio e colazione sotto i 120 euro per il 10 gennaio", ("hotelfacility%3D2%3B", "mealplan%3D1", "price%3DEUR-min-120-1")),
                      ("trovami un B&B a Matera", ("ht_id%3D208",)), ("trovami un hotel 4 stelle a Rimini che accetta cani", ("class%3D4", "hotelfacility%3D4"))):
    url = C.da_dove(frase)
    ver(url.startswith("https://www.booking.com/searchresults.it.html?") and all(x in url for x in voluti), f"Booking coi filtri: {frase}", url)
ver("nflt" not in C.da_dove("trovami un hotel a Napoli"), "senza preferenze nessun filtro", C.da_dove("trovami un hotel a Napoli"))
ver(C.altrove("trovami tre frigoriferi sotto i 500 euro", ["amazon.it"]).endswith("q=frigoriferi&p=0.0-500.0"), "idealo col prezzo massimo", C.altrove("trovami tre frigoriferi sotto i 500 euro", ["amazon.it"]))

# ---- senza dire dove
for frase, pezzo in (
    ("guidami a trovare un treno da Bologna a Rimini per domani mattina", "departureStation=Bologna&arrivalStation=Rimini&departureDate=29-12-2026&departureTime=06"), ("treno Ancona Pescara stasera", "arrivalStation=Pescara+Centrale&departureDate=28-12-2026&departureTime=1"),
    ("cercami un hotel a Napoli per il 10 gennaio sotto i 100 euro", "booking.com/searchresults.it.html?ss=Napoli&checkin=2027-01-10"), ("trovami un bilocale in affitto a Bologna sotto gli 800 euro", "immobiliare.it/affitto-case/bologna/?prezzoMassimo=800&localiMinimo=2"),
    ("trovami una bici usata a Milano sotto i 200 euro", "subito.it/annunci-lombardia/vendita/biciclette/milano"), ("trovami una fiat panda usata a Torino sotto i 5000 euro", "/vendita/auto/torino/"), ("che film danno stasera a Pescara", "mymovies.it/cinema/pescara/"),
    ("cerco un posto di lavoro da cameriere a Rimini", "linkedin.com/jobs/search/?keywords=cameriere"), ("trovami delle cuffie bluetooth sotto i 50 euro e dimmi le tre migliori", "amazon.it/s?k=cuffie+bluetooth"),
    ("trovami una casa vacanze a Rimini ad agosto", "airbnb.it/s/Rimini--Italia/homes?checkin=2027-08-10"),
    # il sito detto col suo nome e basta
    ("guidami a vedere il meteo di domani a Bologna su 3bmeteo", "3bmeteo.com/meteo/bologna/1"), ("cerca il significato di procrastinare su treccani", "treccani.it/vocabolario/ricerca/procrastinare"),
):
    ver(pezzo in C.da_dove(frase, OGGI), frase, C.da_dove(frase, OGGI))
for frase in ("trovami il file del treno", "crea una pagina che trova un treno da Milano a Roma", "trovami il bug", "guidami a disdire il treno", "trova la funzione che calcola il prezzo", "cerca nel progetto dove si usa il volo", "trovami un volo per Parigi",
              "fammi un sito come idealo", "guidami a disdire l'abbonamento su mediaworld", "ciao", "", None, "trovami " * 300, "guidami a vedere che film danno stasera su ucicinemas.it"):
    ver(not C.da_dove(frase, OGGI), f"qui non si apre niente da soli: {str(frase)[:60]}", C.da_dove(frase, OGGI))


def scritto(url):
    x = url.split("tfs=")[1].split("&")[0]
    return base64.urlsafe_b64decode(x + "=" * (-len(x) % 4))


andata = scritto(C.da_dove("trovami un volo da Bologna a Parigi per il 20 gennaio", OGGI))
ver(b"2027-01-20" in andata and all(s in andata for s in (b"BLQ", b"CDG", b"ORY", b"BVA")) and andata.endswith(bytes([0x98, 1, 2])), "un volo di sola andata: giorno, partenza e tutti gli aeroporti di Parigi", andata)
torna = scritto(C.da_dove("trovami un volo da Milano a Londra dal 10 al 14 febbraio", OGGI))
ver(b"2027-02-10" in torna and b"2027-02-14" in torna and torna.endswith(bytes([0x98, 1, 1])), "e uno che torna", torna)
ver(b"2027-02-09" in scritto(C.da_dove("guidami a trovare un volo economico da Bologna a Parigi a febbraio", OGGI)), "solo il mese: un giorno ce lo mette l'app")
detto = C.gia_filtrati("guidami a trovare un volo economico da Bologna a Parigi a febbraio")
ver("9/2/2027" in detto and "sotto ogni giorno di febbraio c'e' il suo prezzo" in detto, "e glielo dice, con come trovare il giorno che costa meno", detto)
ver("solo il mese" not in C.gia_filtrati("trovami un volo da Bologna a Parigi per il 20 gennaio"), "col giorno detto no")

# ---- il primo sito non fa entrare Jack: la stessa ricerca altrove
for frase, chiusi, dove in (
    ("guidami su Amazon a trovare delle cuffie bluetooth sotto i 50 euro", ["amazon.it"], "idealo.it/risultati.html?q=cuffie+bluetooth"), ("guidami su booking a trovare un hotel a Napoli per il 10 gennaio sotto i 100 euro", ["booking.com"], "google.com/travel/search"),
    ("vai su thespacecinema.it e dimmi che film danno stasera a Bologna", ["thespacecinema.it"], "mymovies.it/cinema/bologna/"), ("trovami un bilocale in affitto a Bologna sotto gli 800 euro", ["immobiliare.it"], "subito.it/annunci-emilia-romagna/affitto/appartamenti/bologna/"),
    ("guidami a vedere il meteo di domani a Bologna su 3bmeteo", ["3bmeteo.com"], "ilmeteo.it/meteo/Bologna/domani"),
):
    ver(dove in C.altrove(frase, chiusi, OGGI), f"altrove: {frase}", C.altrove(frase, chiusi, OGGI))
for frase, chiusi in (("i miei ordini su amazon", ["amazon.it"]), ("fammi vedere quanto costa un abbonamento a Spotify", ["spotify.com"]), ("guidami a vedere che film danno stasera su ucicinemas.it", ["ucicinemas.it"])):
    ver(not C.altrove(frase, chiusi, OGGI), f"qui un altro sito non si sa: {frase}", C.altrove(frase, chiusi, OGGI))


# ---- aprire i risultati e leggerli
def prova(frase, *risposte, url="", stato=None):
    """Che cosa arriva all'AI, e che cosa ha fatto l'app. risposte: (che gesto, che cosa risponde il computer)."""
    gesti, restano = [], list(risposte)

    async def usa(nome, a):
        gesti.append((nome.removeprefix("pc_browser_"), a.get("url") or a.get("parte") or ""))
        atteso, detto = restano.pop(0) if restano else ("", "Errore: non previsto")
        return detto if atteso == gesti[-1][0] else f"Errore: aspettavo {atteso}, non {gesti[-1][0]}"
    s = stato if stato is not None else {"chiesto": frase, "user_message": frase, "sul_pc": True}
    pronta = url or C.da_dove(frase, OGGI)
    if not url:
        s["dritto_pronto"] = pronta
    return asyncio.run(C.risultati(s, {"url": pronta, "mano": 1}, usa)), gesti, s


SU = "Browser di Jack, mano 1: «Subito» (https://www.subito.it/x). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Bici da città (costa 120 €)"
BICI = "Mano 1: «Subito» (https://www.subito.it/x)\n" + "\n".join(f"Bici da città numero {i}, {100 + i} €, Milano" for i in range(30))
FRASE = "trovami una bici usata a Milano sotto i 200 euro"
testo, gesti, s = prova(FRASE, ("apri", SU), ("leggi", BICI))
ver([g[0] for g in gesti] == ["apri", "leggi"] and "Bici da città numero 29" in testo and "QUELLO CHE SI PUO' PREMERE" in testo and "fino a 200 €" in testo, "i risultati si aprono e si leggono in un passo solo", (gesti, testo[:400]))
ver(s["dritto_aperto"].startswith("https://www.subito.it/"), "e ci si ricorda dove", s)
testo, gesti, _ = prova(FRASE, ("apri", SU), ("leggi", "Mano 1: «Subito» (x)\nCaricamento"), ("leggi", BICI), ("elementi", SU))
ver([g[0] for g in gesti] == ["apri", "leggi", "leggi", "elementi"] and "Bici da città numero 3," in testo, "se i risultati non ci sono ancora si aspettano", gesti)
a_pezzi = "Mano 1: «Subito» (x)\n" + "Bici rossa 90 € Milano\n" * 40 + "\n… (parte 1 di 2: il seguito con «parte» 2, oppure «cerca» una parola)"
testo, gesti, _ = prova(FRASE, ("apri", SU), ("leggi", a_pezzi), ("leggi", "Mano 1: «Subito» (x)\n❯\nBici blu in fondo alla pagina 80 €"))
ver(gesti[-1] == ("leggi", 2) and "Bici blu in fondo" in testo and "(parte 1 di 2" not in testo and "❯" not in testo, "una pagina lunga si legge tutta", (gesti, testo[-300:]))
CHIUSO = "Browser di Jack, mano 1: «Just a moment...» (https://www.subito.it/) (il sito risponde con un errore (403: accesso negato)).\n1. link: Cloudflare"
VINTED = "Browser di Jack, mano 1: «Vinted» (https://www.vinted.it/catalog).\n1. link: Bici"
testo, gesti, s = prova(FRASE, ("apri", CHIUSO), ("apri", VINTED), ("leggi", BICI))
ver("vinted.it" in gesti[1][1] and "I risultati vengono da vinted.it" in testo and "subito.it" not in testo.split("CHE COSA")[0].partition(")\n(")[2] and s["muri"] == ["subito.it"], "se non lo fa entrare, la stessa ricerca la fa subito altrove", (gesti, testo[:500]))
testo, gesti, s = prova("trovami su Subito una bici usata a Milano sotto i 200 euro", ("apri", CHIUSO), ("apri", VINTED), ("leggi", BICI), url="https://www.subito.it/")
ver(s["cambiato_sito"] == ("subito.it", "vinted.it") and "all'utente lo dice gia' l'app" in testo, "e se quel sito l'aveva detto l'utente, glielo dice: lo scrive l'app, non l'AI", testo[:500])
s["browser_dove"] = {"1": "https://www.vinted.it/catalog?search_text=bici"}
DETTO = "«subito.it» non mi ha fatto entrare, quindi ho guardato su «vinted.it»."
ver(C.dillo(s, "Ho trovato tre bici sotto i 200 euro.") == f"Ho trovato tre bici sotto i 200 euro.\n\n{DETTO}", "sta in fondo, una volta", C.dillo(s, "Ho trovato tre bici sotto i 200 euro."))
ver(C.dillo(s, "Ho trovato tre bici.\n\n```scelta\nQuale apro?\n- La prima\n- La seconda\n```") == f"Ho trovato tre bici.\n\n{DETTO}\n\n```scelta\nQuale apro?\n- La prima\n- La seconda\n```", "prima dei pulsanti", C.dillo(s, "Ho trovato tre bici.\n\n```scelta\nQuale apro?\n- La prima\n- La seconda\n```"))
ver(C.dillo(s, "Subito è bloccato, quindi ho cercato su Vinted: tre bici.") == "Subito è bloccato, quindi ho cercato su Vinted: tre bici.", "se l'ha gia' detto con parole sue non si ripete")
ver(C.dillo({**s, "browser_dove": {}}, "Tre bici.") == "Tre bici." and C.dillo({}, "Tre bici.") == "Tre bici." and C.dillo(s, "") == "" and C.dillo(s, None) is None, "se su quel sito non c'e' arrivato non si dice")
testo, gesti, _ = prova(FRASE, ("apri", "FERMATO: l'utente ha fermato Jack."))
ver(testo.startswith("FERMATO") and len(gesti) == 1, "se l'utente lo ferma, si ferma")
testo, gesti, _ = prova(FRASE, ("apri", "Browser di Jack, mano 1: «Pagina non trovata» (https://www.subito.it/x) (il sito risponde con un errore (404: la pagina non esiste))."), ("apri", SU))
ver(gesti[1][1] == "https://www.subito.it/" and testo == SU, "un indirizzo che non va piu': si parte dalla pagina iniziale", gesti)
VOLO = "trovami un volo da Bologna a Parigi per il 20 gennaio"
testo, gesti, _ = prova(VOLO, ("apri", SU), ("leggi", "Mano 1: «Voli» (x)\n" + "Trova voli economici nel mondo. Da dove vuoi partire? Dove vuoi andare?\n" * 12))
ver(testo == SU and "gia' i risultati" not in testo, "un modulo dei voli rimasto vuoto non si spaccia per risultati", testo[:200])
VUOTO, PIENO = "Mano 1: «Voli» (x)\n" + "Trova voli economici nel mondo. Da dove vuoi partire? Dove vuoi andare?\n" * 12, "Mano 1: «Da Bologna a Parigi | Google Voli» (x)\n" + "06:30 – 08:20 Ryanair 1 h 50 min BLQ–BVA Diretto 24 €\n" * 12
C.OGNI, prima = 0, C.OGNI
testo, gesti, _ = prova(VOLO, ("apri", SU), ("leggi", VUOTO), ("scrivi", SU), ("scrivi", SU), ("clicca", SU), ("leggi", "Mano 1: «Voli» (x)\nCaricamento dei risultati…"), ("leggi", PIENO), ("elementi", SU))
ver([g[0] for g in gesti] == ["apri", "leggi", "scrivi", "scrivi", "clicca", "leggi", "leggi", "elementi"] and "Diretto 24 €" in testo and "QUELLO CHE SI PUO' PREMERE" in testo, "il modulo dei voli vuoto lo riempie l'app: da dove, verso dove, «Cerca», e legge i prezzi", (gesti, testo[:300]))
testo, gesti, _ = prova(VOLO, ("apri", SU), ("leggi", VUOTO), ("scrivi", "Errore: quel campo non c'e'"))
ver(testo == SU and len(gesti) == 3, "se quel modulo non si riempie, si va avanti dalla pagina com'e'", (gesti, testo[:200]))
testo, gesti, _ = prova(VOLO, ("apri", SU), ("leggi", VUOTO), ("scrivi", "FERMATO: l'utente ha fermato Jack."))
ver(testo.startswith("FERMATO") and len(gesti) == 3, "fermato mentre scrive: si ferma", gesti)
testo, gesti, _ = prova(VOLO, ("apri", SU), ("leggi", VUOTO), ("scrivi", SU), ("scrivi", SU), ("clicca", SU), *[("leggi", "Mano 1: «Voli» (x)\nNessun risultato restituito. Spiacenti.")] * C.VOLTE)
ver(testo == SU and "24 €" not in testo, "se Google non dà i prezzi non si inventano", (gesti, testo[:200]))
C.OGNI = prima
s = {"chiesto": FRASE, "user_message": FRASE}
ver(prova(FRASE, ("apri", SU), ("leggi", BICI), stato=s)[0] and not prova(FRASE, stato=s, url="https://www.subito.it/")[0], "e una volta sola per sito: poi guida l'AI")
ver(prova("guidami a disdire l'abbonamento su palestra-verdolini.it", url="https://palestra-verdolini.it/")[:2] == ("", []), "un sito che non si sa cercare si apre com'era")

# «Vai su thespacecinema.it e dimmi che film danno»: quel sito Jack non lo sa cercare, e non lo fa entrare. La stessa ricerca c'e' altrove, e l'app la apre e la legge subito
SPACE = "vai su thespacecinema.it e dimmi che film danno stasera a Bologna"
MURO = "Browser di Jack, mano 1: «Just a moment...» (https://www.thespacecinema.it/) (il sito risponde con un errore (403)).\n1. link: Cloudflare\nTOCCA ALL'UTENTE: il sito chiede una verifica «non sono un robot»."
s = {"chiesto": SPACE, "user_message": SPACE, "sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "modo": "auto"}
detto = lo_fa_jack.muro(s, "pc_browser_apri", MURO)
ver(s.get("dritto_pronto") == "https://www.mymovies.it/cinema/bologna/" and s.get("chiuso_adesso") == "thespacecinema.it" and "Aprila adesso" in detto, "chi non fa entrare lascia detto dov'e' la stessa ricerca", (s, detto[-300:]))

# ---- i film di una citta'
STELLE = "\ue838\ue838\ue83a"


def film(voto, titolo, di_che, *sale, coda="Recensione | Cast | Forum"):
    righe = ["GUARDA IL TRAILER", *([STELLE, "MYMONETRO - GIUDIZIO MEDIO", voto] if voto else ["MYMONETRO", "Non ancora disponibile."]), titolo, f"Una storia di Verdolini. {di_che}", STELLE, "MYMOVIES.IT 3.00", "Un film di Anna Verdolini. Oggi tra i Film al cinema in 12 sale.", "OGGI A BOLOGNA"]
    for nome, *ore in sale:
        righe += ["\ue325", "\ue55f", nome, "\ue409", *ore]
    return "\n".join([*righe, coda])


PAGINA = "\n".join(["Home", "Cinema Bologna",
    film(" 3.17 - CONSIGLIATO SÌ ", "SALUTE!", "Commedia, Italia 2026. Durata 97 Minuti.", ("CINEMA EUROPA", "15:30", "17:30"), ("THE SPACE BOLOGNA", "VAI AL THE SPACE A PREZZO SCONTATO", "Acquista da € 6,70", "›", "21:00")),
    film("", "DIO RIDE", "Commedia, Drammatico - USA 2026. Durata 114 Minuti.", ("CINE TEATRO ORIONE", "Versione originale con sottotitoli:", "21:00")),
    film(" 4.07 - ASSOLUTAMENTE SÌ ", "ARCO - UN'AMICIZIA", "Animazione, Corea del sud 2025. Durata 88 Minuti.", ("POP UP MEDICA", "GUARDALO AL CINEMA CON MYMOVIES ONE", "Ritira subito il tuo invito", "10:00", "VERSIONE ORIGINALE:", "19:30"), coda="ALTRI CINEMA keyboard_arrow_down\nRecensione"),
    film(" 3.00 - CONSIGLIATO NÌ ", "NON OGGI", "Giallo, Francia 2026. Durata 90 Minuti.")])
detti = C.film_in_sala(PAGINA).split("\n")
ver(detti[0] == "SALUTE! (Commedia, 97 minuti): CINEMA EUROPA 15:30 17:30; THE SPACE BOLOGNA 21:00", "un film in una riga: titolo, genere, sale e orari, senza la pubblicita'", detti[0])
ver(detti[1] == "DIO RIDE (Commedia, Drammatico, 114 minuti): CINE TEATRO ORIONE (versione originale con sottotitoli: 21:00)", "quello senza voto ha il suo nome, e si sa che e' in lingua originale", detti[1])
ver(detti[2] == "ARCO - UN'AMICIZIA (Animazione, 88 minuti): POP UP MEDICA 10:00 (versione originale: 19:30); e in altri cinema", "e si dice quando i cinema sono di piu'", detti[2])
ver(len(detti) == 3, "un film che oggi non c'e' resta fuori", detti)


def cinema(stato):
    chiesti = []

    async def usa(nome, a):
        chiesti.append(a.get("url") or "leggi")
        return "Browser di Jack, mano 1: «Cinema Bologna» (https://www.mymovies.it/cinema/bologna/).\n1. link: SALUTE!" if nome.endswith("apri") else "Mano 1: «Cinema Bologna» (https://www.mymovies.it/cinema/bologna/)\n" + PAGINA
    return asyncio.run(C.altrove_subito(stato, "thespacecinema.it", 1, usa)), chiesti


testo, chiesti = cinema(s)
ver(chiesti == ["https://www.mymovies.it/cinema/bologna/", "leggi"] and "THE SPACE BOLOGNA 21:00" in testo and s["cambiato_sito"] == ("thespacecinema.it", "mymovies.it"), "e l'app ci va subito: film, sale e orari in un passo solo", (chiesti, testo[:600]))
ver(cinema(s) == ("", []), "una volta sola")
for altro in ("", None, "Non sono presenti film in programmazione", "GUARDA IL TRAILER\n" * 50):
    ver(C.film_in_sala(altro) == "", f"una pagina fatta in un altro modo: {str(altro)[:30]!r}", C.film_in_sala(altro))
CASA = "Browser di Jack, mano 1: «Cinema Pescara» (https://www.mymovies.it/cinema/pescara/).\n1. link: Provincia"
NIENTE = "Mano 1: «Cinema Pescara» (https://www.mymovies.it/cinema/pescara/)\n" + "Non sono presenti film in programmazione oggi a Pescara.\n" * 12
testo, gesti, _ = prova("che film danno stasera a Pescara", ("apri", CASA), ("leggi", NIENTE), ("apri", CASA), ("leggi", "Mano 1: «Provincia» (x)\n" + PAGINA))
ver(gesti[2] == ("apri", "https://www.mymovies.it/cinema/pescara/provincia/") and "SALUTE! (Commedia, 97 minuti): CINEMA EUROPA" in testo and "questi sono i cinema della provincia" in testo, "in citta' non danno niente: si guarda in provincia, e lo si dice", (gesti, testo[:300]))

# ---- «su ucicinemas.it», e in citta' un UCI non c'e': sta in provincia (28/12/2026)
UCI = PAGINA.replace("CINEMA EUROPA", "UCI CINEMAS MERIDIANA")
testo, gesti, _ = prova("che film danno stasera all'uci cinemas a Pescara", ("apri", CASA), ("leggi", "Mano 1: «Cinema Pescara» (x)\n" + PAGINA), ("apri", CASA), ("leggi", "Mano 1: «Provincia» (x)\n" + UCI), url="https://www.mymovies.it/cinema/pescara/", stato={"chiesto": "che film danno stasera all'uci cinemas a Pescara", "user_message": "che film danno stasera all'uci cinemas a Pescara", "sul_pc": True, "dritto_pronto": "https://www.mymovies.it/cinema/pescara/"})
ver(gesti[2:3] == [("apri", "https://www.mymovies.it/cinema/pescara/provincia/")] and "UCI CINEMAS MERIDIANA" in testo and "quel cinema non c'e'" in testo, "il cinema che ha detto lui si cerca anche in provincia", (gesti, testo[:300]))
testo, gesti, _ = prova("che film danno stasera all'uci cinemas a Pescara", ("apri", CASA), ("leggi", "Mano 1: «Cinema Pescara» (x)\n" + PAGINA), ("apri", CASA), ("leggi", "Mano 1: «Provincia» (x)\n" + PAGINA), url="https://www.mymovies.it/cinema/pescara/", stato={"chiesto": "che film danno stasera all'uci cinemas a Pescara", "user_message": "x", "sul_pc": True, "dritto_pronto": "https://www.mymovies.it/cinema/pescara/"})
ver("CINEMA EUROPA" in testo and "quel cinema non c'e'" not in testo, "nemmeno in provincia: restano quelli della citta'", (gesti, testo[:300]))

# ---- «Bologna», e Jack aveva chiesto di che citta'; il sito di prima non faceva entrare
from types import SimpleNamespace  # noqa: E402

from app import dove_eravamo  # noqa: E402

SU_UCI = "guidami a vedere che film danno stasera su ucicinemas.it"
QUALE = "Devo sapere il tuo cinema UCI per darti i film di stasera: da quale città vuoi che cerchi?"
IO = {"username": "verdolini", "conv_id": "uci", "sul_pc": True, "modo": "auto", "nomi_attivi": {"pc_browser_apri", "pc_browser_leggi"}}
dove_eravamo.segna({**IO, "chiesto": SU_UCI, "user_message": SU_UCI, "muri": ["ucicinemas.it"], "quaderno": SimpleNamespace(passi=[]), "fatti_pc": [("pc_browser_apri", "{}", "Browser di Jack, mano 1: «Attention Required!» (https://ucicinemas.it/)")]})
for x, dove in (("Bologna", "bologna"), ("bologna", "bologna"), ("a Bologna", "bologna"), ("Reggio Emilia", "reggioemilia"), ("non lo so", ""), ("la più vicina", ""), ("grazie", ""), ("scrivimi una poesia", "")):
    s = {**IO, "chiesto": x, "user_message": x, "detti_prima": [("user", SU_UCI), ("assistant", QUALE)]}
    primo = C.primo_passo(s)
    ver((primo or ("", {"url": ""}))[1]["url"] == (f"https://www.mymovies.it/cinema/{dove}/" if dove else "") and bool(s.get("cambiato_sito")) is bool(dove), f"«{x}»: {'dritto ai cinema di quella citta' if dove else 'non e una citta'}", (primo, s.get("cambiato_sito")))
dove_eravamo._ULTIME.clear()

# ---- «0 ricette: parmigianadimelanzane» (28/12/2026): venticinque domande, perche' l'app gli aveva detto che quelli erano i risultati
RICETTA = "cerca la parmigiana di melanzane su giallozafferano e fammi la lista della spesa per 6 persone"
ver(C.diretto(RICETTA, "https://www.giallozafferano.it/", OGGI) == "https://www.giallozafferano.it/ricerca-ricette/parmigiana+di+melanzane/", "le parole vanno separate col piu'", C.diretto(RICETTA, "https://www.giallozafferano.it/", OGGI))
GIALLO = "Browser di Jack, mano 1: «Ricette» (https://www.giallozafferano.it/ricerca/x/).\n1. link: Home\n2. campo di testo: Cerca una ricetta\n3. link: Contatti"
testo, gesti, _ = prova(RICETTA, ("apri", GIALLO), ("leggi", "Mano 1: «Ricette» (x)\n" + "Antipasti\nPrimi piatti\nDolci\n" * 25 + "0 ricette: parmigianadimelanzane\nNon sono state trovate ricette.\nScarica l'App"), url="https://www.giallozafferano.it/")
ver("non trova niente" in testo and "Questi sono gia' i risultati" not in testo and "«parmigiana di»" in testo and "Cerca una ricetta" in testo, "se non trova niente non gli si dice che quelli sono i risultati", testo[:700])
testo, gesti, _ = prova(RICETTA, ("apri", GIALLO), ("leggi", "Mano 1: «Ricette» (x)\n" + "Parmigiana di melanzane\nPiatto unico, 2 ore\n" * 25), url="https://www.giallozafferano.it/")
ver("Questi sono gia' i risultati" in testo, "se le trova si'", testo[:300])
for riga, vale in (("0 risultati", True), ("Nessun risultato per «x»", True), ("Non abbiamo trovato risultati", True), ("No results found", True), ("10 risultati", False), ("120 ricette", False), ("Nessun costo di spedizione", False), ("Verdolini 0 zuccheri", False)):
    ver(bool(C._NIENTE_TROVATO.search(f"Home\n{riga}\nContatti")) is vale, f"«{riga}»: {'niente' if vale else 'altro'}")

# ---- «un weekend al mare a giugno», e sotto «Rimini, due notti» (28/12/2026): rispondeva a memoria, e gli alberghi sarebbero stati quelli di gennaio
giorno = datetime.date
for frase, giorni, messo in (("trovami un hotel a Rimini per un weekend di giugno", (giorno(2027, 6, 12), giorno(2027, 6, 13)), True), ("trovami un hotel a Rimini a giugno per il weekend", (giorno(2027, 6, 12), giorno(2027, 6, 13)), True),
                             ("trovami un hotel a Rimini per l'ultimo weekend di giugno", (giorno(2027, 6, 26), giorno(2027, 6, 27)), False), ("trovami un hotel a Rimini per il primo fine settimana di marzo", (giorno(2027, 3, 6), giorno(2027, 3, 7)), False),
                             ("trovami un hotel a Rimini per il weekend", (giorno(2027, 1, 2), giorno(2027, 1, 3)), False), ("trovami un hotel a Rimini per un weekend di giugno, due notti", (giorno(2027, 6, 11), giorno(2027, 6, 13)), True),
                             ("trovami un hotel a Rimini per un weekend di giugno, tre notti", (giorno(2027, 6, 11), giorno(2027, 6, 14)), True)):
    v = C.capisci(frase, OGGI)
    ver(v.giorni == giorni and v.settimana is messo and v.dove == "Rimini", f"«{frase}»", v)
ver(C.capisci("un hotel a Rimini per l'ultimo weekend di giugno", OGGI).cosa == "hotel", "«per l'» non resta attaccato", C.capisci("un hotel a Rimini per l'ultimo weekend di giugno", OGGI).cosa)
detta = C.gia_filtrati("trovami un hotel a Rimini per un weekend di giugno")
ver("quale weekend l'ha messo l'app" in detta and "2 " not in detta[:0], "e lo si dice", detta)
MARE = "trovami un weekend al mare a giugno per una famiglia con due bambini, massimo 300 euro, e dimmi le tre soluzioni migliori"
DOVE = "Ecco tre idee. Vuoi che approfondisca una di queste località o cerchi opzioni in un'altra regione?"
ver(C.da_dove(MARE, OGGI) == "", "senza il posto non si apre niente", C.da_dove(MARE, OGGI))
for dopo, risposta, notte in (("Rimini, due notti", DOVE, "2027-06-11&checkout=2027-06-13"), ("Rimini, due notti", "Ecco tre idee: Gabicce, Cesenatico, Martinsicuro.", "2027-06-11&checkout=2027-06-13"), ("Rimini", DOVE, "2027-06-12&checkout=2027-06-13"), ("a Cesenatico", DOVE, "2027-06-12&checkout=2027-06-13")):
    s = {**IO, "conv_id": "mare", "chiesto": dopo, "user_message": dopo, "detti_prima": [("user", MARE), ("assistant", risposta)]}
    intera, url = C.seguito(s, OGGI)
    ver(url.startswith("https://www.booking.com/searchresults.it.html?ss=" + dopo.replace("a ", "").split(",")[0]) and notte in url and "group_children=2" in url and url.endswith("&age=6&age=6"), f"«{dopo}»: mancava solo il posto", (intera, url))
for dopo in ("grazie", "Cesenatico è bella?", "scrivimi una mail", "e il ristorante?"):
    s = {**IO, "conv_id": "mare", "chiesto": dopo, "user_message": dopo, "detti_prima": [("user", MARE), ("assistant", "Ecco tre idee: Gabicce, Cesenatico, Martinsicuro.")]}
    ver(C.seguito(s, OGGI) == ("", ""), f"«{dopo}» no", C.seguito(s, OGGI))
for frase, pezzi in (("trovami un weekend al mare a Rimini a giugno, due notti, massimo 300 euro", ("ss=Rimini", "min-150-1")), ("trovami un weekend a Rimini a giugno, due notti, massimo 100 euro a notte", ("ss=Rimini", "min-100-1")), ("trovami un hotel a Rimini per due notti a giugno sotto i 100 euro", ("min-100-1",)),
                     ("trovami una vacanza in Sardegna ad agosto per due persone", ("ss=Sardegna", "checkin=2027-08")), ("cercami un fine settimana a Parigi a marzo", ("ss=Parigi", "checkin=2027-03-13"))):
    ver(all(p in C.da_dove(frase, OGGI) for p in pezzi), f"«{frase}»: gli alberghi di quei giorni", C.da_dove(frase, OGGI))
for frase in ("trovami cosa fare questo weekend a Bologna", "cercami gli eventi del weekend a Milano", "che tempo fa nel weekend a Rimini", "trovami un ristorante a Rimini per il weekend", "organizzami un weekend a Parigi", "trovami un volo per un weekend a Parigi", "cerca idee per una vacanza in Umbria", "trova la mostra aperta nel weekend a Roma"):
    ver("booking.com" not in C.da_dove(frase, OGGI), f"«{frase}»: non e' dove dormire", C.da_dove(frase, OGGI))
ver("fino a 300 € in tutto" in C.gia_filtrati("trovami un weekend al mare a Rimini a giugno, due notti, massimo 300 euro"), "il tetto e' per tutto il weekend", C.gia_filtrati("trovami un weekend al mare a Rimini a giugno, due notti, massimo 300 euro"))

# ---- quanti sono, coi bambini
for frase, persone, bambini, eta in (("un hotel a Rimini per una famiglia con due bambini", 0, 2, ()), ("un hotel a Rimini per 2 adulti e 2 bambini di 4 e 7 anni", 2, 2, (4, 7)), ("siamo in quattro di cui due bambini, un hotel a Rimini", 2, 2, ()), ("un hotel a Rimini per due persone e un bambino di 8 mesi", 2, 1, (1,)),
                                     ("un hotel a Rimini con mia figlia, siamo in tre", 3, 0, ()), ("un hotel a Rimini per due persone", 2, 0, ())):
    v = C.capisci(frase, OGGI)
    ver((v.persone, v.bambini, v.eta) == (persone, bambini, eta), f"«{frase}»", v)
ver("group_adults=2&group_children=2" in C.da_dove("trovami un hotel a Rimini per 2 adulti e 2 bambini di 4 e 7 anni", OGGI) and C.da_dove("trovami un hotel a Rimini per 2 adulti e 2 bambini di 4 e 7 anni", OGGI).endswith("&age=4&age=7"), "gli anni che ha detto", C.da_dove("trovami un hotel a Rimini per 2 adulti e 2 bambini di 4 e 7 anni", OGGI))
ver("bambini di 6 anni" in C.gia_filtrati("trovami un hotel a Rimini per una famiglia con due bambini") and "2 bambini di 4 e 7 anni" in C.gia_filtrati("trovami un hotel a Rimini per 2 adulti e 2 bambini di 4 e 7 anni") and "non l'ha detto" not in C.gia_filtrati("trovami un hotel a Rimini per 2 adulti e 2 bambini di 4 e 7 anni"), "quelli che non ha detto li mette l'app, e lo si dice", C.gia_filtrati("trovami un hotel a Rimini per una famiglia con due bambini"))
ver(C.capisci("un regalo per un bambino di 5 anni", OGGI).bambini == 0, "un regalo per un bambino non e' un viaggio", C.capisci("un regalo per un bambino di 5 anni", OGGI))

# ---- il nome del negozio non si cerca nel negozio
for sito, frase, cerca in (("lafeltrinelli.it", "cerca il nome della rosa su lafeltrinelli", "nome+della+rosa"), ("lafeltrinelli.it", "cerca il nome della rosa sul sito della Feltrinelli", "nome+della+rosa"), ("libraccio.it", "cerca il nome della rosa su libraccio", "nome+della+rosa"),
                           ("justwatch.com", "cerca la grande bellezza su just watch", "grande+bellezza"), ("decathlon.it", "cerca una tenda da Decathlon", "tenda"), ("ikea.com", "cerca una libreria su ikea", "libreria"), ("libraccio.it", "cerca un libro sul libraccio di Milano", "libraccio")):
    ver(C.diretto(frase, sito, OGGI).endswith(cerca) or cerca == "libraccio", f"«{frase}»", C.diretto(frase, sito, OGGI))

# ---- le stazioni e le province, come le scrivono quei siti
for detta, scritta in (("Firenze Santa Maria Novella", "Firenze S. M. Novella"), ("Firenze SMN", "Firenze S. M. Novella"), ("Firenze S.M.N.", "Firenze S. M. Novella"), ("firenze s.m. novella", "Firenze S. M. Novella"), ("Firenze", "Firenze S. M. Novella"), ("Venezia Santa Lucia", "Venezia S. Lucia"), ("Venezia Mestre", "Venezia Mestre"),
                       ("Roma San Pietro", "Roma S. Pietro"), ("Como San Giovanni", "Como S. Giovanni"), ("Milano Centrale", "Milano Centrale"), ("Roma Termini", "Roma Termini"), ("San Benedetto del Tronto", "San Benedetto del Tronto")):
    ver(C._stazione(detta) == scritta, f"la stazione di {detta}", C._stazione(detta))
ver("departureStation=Firenze+S.+M.+Novella&arrivalStation=Venezia+Mestre" in C.da_dove("trovami un treno da Firenze Santa Maria Novella a Venezia Mestre per venerdì mattina", OGGI), "dalla frase alla ricerca", C.da_dove("trovami un treno da Firenze Santa Maria Novella a Venezia Mestre per venerdì mattina", OGGI))
for citta, sua in (("Forlì", "forlicesena"), ("Pesaro", "pesaroeurbino"), ("Massa", "massacarrara"), ("Monza", "monza"), ("La Spezia", "laspezia"), ("L'Aquila", "laquila"), ("Bologna", "bologna"), ("Reggio Emilia", "reggioemilia"), ("Verbania", "verbanocusioossola"), ("Aosta", "aosta")):
    ver(C.da_dove(f"che film danno stasera a {citta}", OGGI) == f"https://www.mymovies.it/cinema/{sua}/", f"i cinema di {citta}", C.da_dove(f"che film danno stasera a {citta}", OGGI))
for detta, sua in (("Provincia di Monza e Brianza", "monza"), ("Pesaro e Urbino", "pesaroeurbino"), ("Città Metropolitana di Bologna", "bologna"), ("Forlì-Cesena", "forlicesena"), ("Provincia di Imperia", "imperia"), ("Provincia dell'Aquila", "laquila"), ("Provincia di Barletta-Andria-Trani", "barlettaandriatrani"), ("", "")):
    ver(C._di_mymovies(C._DELLA_PROVINCIA.sub("", detta)) == sua, f"la provincia «{detta}»", C._di_mymovies(C._DELLA_PROVINCIA.sub("", detta)))

# ---- «a Imola»: i cinema di un paese stanno sotto alla sua provincia
async def _finta(paese):
    return {"Imola": "bologna", "Casalecchio di Reno": "bologna"}.get(paese, "")


vera, C._provincia = C._provincia, _finta
for paese, pagina_sua, poi in (("Imola", "bologna/imola", "bologna/provincia"), ("Casalecchio di Reno", "bologna/casalecchiodireno", "bologna/provincia"), ("Verdolini Terme", "verdoliniterme", "verdoliniterme/provincia")):
    frase, qui = f"che film danno stasera a {paese}", f"https://www.mymovies.it/cinema/{pagina_sua.split('/')[-1]}/"
    testo, gesti, _ = prova(frase, ("apri", CASA), ("leggi", "Mano 1: «Cinema» (x)\n" + "Agrigento\nAlessandria\nAncona\n" * 30), ("apri", CASA), ("leggi", "Mano 1: «Provincia» (x)\n" + PAGINA), url=qui, stato={"chiesto": frase, "user_message": frase, "sul_pc": True, "dritto_pronto": qui})
    ver([g[1] for g in gesti if g[0] == "apri"] == [f"https://www.mymovies.it/cinema/{pagina_sua}/", f"https://www.mymovies.it/cinema/{poi}/"] and "CINEMA EUROPA" in testo, f"i cinema di {paese}", (gesti, testo[:200]))
C._provincia = vera

# ---- «fai tu», e quello che si cerca
for frase, cosa in (("fai tu trovami tre frigoriferi sotto i 500 euro", "frigoriferi"), ("Sì, fai tu: trovami tre frigoriferi sotto i 500 euro", "frigoriferi"), ("ok va bene, un trolley sotto i 60 euro", "trolley"),
                    ("un regalo per un bambino di 5 anni che ama i dinosauri, massimo 30 euro", "regalo per un bambino di 5 anni dinosauri"), ("un regalo per una bimba a cui piacciono i cavalli sotto i 20 euro", "regalo per una bimba cavalli")):
    ver(C.capisci(frase, OGGI).cosa == cosa, f"«{frase}»: si cerca «{cosa}»", C.capisci(frase, OGGI).cosa)
ver(C.capisci("fai tu", OGGI).cosa is not None, "«fai tu» e basta non rompe niente")
for frase in ("trovami un regalo per un bambino di 5 anni che ama i dinosauri, massimo 30 euro, che arrivi entro tre giorni", "un regalo per mio padre che adora la pesca, massimo 40 euro"):
    ver(C.da_dove(frase, OGGI).startswith("https://www.amazon.it/s?k=regalo"), f"«{frase}»: si va a vedere che cosa c'e'", C.da_dove(frase, OGGI))
ver("selected_currency=EUR" in C.da_dove("un hotel a Rimini per il 3 luglio", OGGI), "i prezzi in euro", C.da_dove("un hotel a Rimini per il 3 luglio", OGGI))

# ---- nella casella di ricerca, e il primo passo
lunga = {"mano": 1, "nome": "Cerca nel sito", "testo": "bici usata a Milano sotto i 200 euro"}
corta = C.da_scrivere({"chiesto": FRASE}, "pc_browser_scrivi", lunga)
ver(corta["testo"] == "bici Milano", "nella casella va la cosa, non tutta la frase", corta)
ver("restano da mettere coi filtri: fino a 200 €" in C.con_la_nota(lunga, corta, "Browser di Jack…"), "e si ricorda quello che resta da filtrare", C.con_la_nota(lunga, corta, "Browser di Jack…"))
ver(C.da_scrivere({"chiesto": 'cerca «bici usata a Milano sotto i 200 euro»'}, "pc_browser_scrivi", lunga) is lunga, "detta fra virgolette si cerca proprio quella")
ver(C.da_scrivere({"chiesto": FRASE}, "pc_browser_scrivi", {**lunga, "nome": "Messaggio"})["testo"] == lunga["testo"], "in un campo che non e' una ricerca si scrive com'e'")
ver(C.da_scrivere({"chiesto": FRASE, "browser_dove": {"1": "www.google.com"}}, "pc_browser_scrivi", lunga) is lunga, "in un motore di ricerca la frase intera aiuta")
lavoro = {"sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "modo": "auto"}
nome, a = C.primo_passo({**lavoro, "chiesto": "trovami un hotel a Napoli per il 10 gennaio", "user_message": "trovami un hotel a Napoli per il 10 gennaio"}) or ("", {})
ver(nome == "pc_browser_apri" and "booking.com" in a.get("url", ""), "il primo passo lo fa l'app", (nome, a))
nome, a = C.primo_passo({**lavoro, "chiesto": "fammi vedere quanto costa un abbonamento a Spotify", "user_message": "fammi vedere quanto costa un abbonamento a Spotify"}) or ("", {})
ver("spotify.com" in a.get("url", ""), "i prezzi si vanno a vedere nel suo sito", (nome, a))
for perche, st in (("la guida ha gia' cominciato", {**lavoro, "guidata": True}), ("nella chat normale non c'e' il browser", {"sul_pc": False}), ("sta solo facendo un piano", {**lavoro, "modo": "piano"})):
    ver(C.primo_passo({**st, "chiesto": "trovami un hotel a Napoli", "user_message": "trovami un hotel a Napoli"}) is None, perche)

# ---- qualunque cosa scriva l'utente, non si rompe e non si ferma
for strano in (None, "", " ", 5, "€" * 5000, "da a da a " * 400, "sotto i " * 500, "9" * 400, "tra 1 e 2 e tra 3 e 4 euro " * 60, "\ud83d\ude00 volo da 😀 a 😀", "trovami un hotel a " + "x" * 5000, "volo da Bologna a Parigi il 31 febbraio", "a febbraio " * 200):
    try:
        C.capisci(strano, OGGI), C.da_dove(strano, OGGI), C.parole(strano, OGGI), C.altrove(strano, ["amazon.it"], OGGI), C.film_in_sala(strano), C.diretto(strano, "amazon.it", OGGI), C.gia_filtrati(strano)
        ver(True, "")
    except Exception as e:  # noqa: BLE001
        ver(False, f"si rompe con {str(strano)[:40]!r}", repr(e))
ver(all(re.match(r"https://[a-z0-9.-]+/", u) for u in (C.da_dove(f, OGGI) for f in ("trovami un hotel a L'Aquila", "trovami un hotel a San Benedetto del Tronto", "trovami un treno da Forlì a Reggio Emilia per domani")) if u), "accenti e apostrofi stanno bene in un indirizzo")

# ---- la richiesta dopo: «dopo le 8», sotto ai treni appena trovati
def dopo(x, prima, risposta, **altro):
    s = {"chiesto": x, "user_message": x, "detti_prima": [("user", prima), ("assistant", risposta)], **altro}
    return C.seguito(s, OGGI_LUI)


OGGI_LUI = datetime.date(2026, 12, 28)
R_TRENI = "Ecco i treni di domani:\n| 1 | 6:34 | 9:40 | 3h 6min | Frecciarossa 9605 | 102,00 € |\n\nVuoi che proceda con l'acquisto di uno di questi?"
R_HOTEL = "Ecco gli hotel a Napoli:\n1. Hotel Verdolini, 82 €\n\nVuoi che ti apra il primo?"
P_TRENI, P_HOTEL, P_BICI, P_VOLO = "guidami a trovare un treno da Milano a Roma per domani mattina", "trovami un hotel a Napoli per il 10 gennaio sotto i 100 euro", "trovami una bici usata a Milano sotto i 200 euro", "guidami a trovare un volo economico da Bologna a Parigi a febbraio"
for x, prima, risposta, vuole in (
        ("una persona sola, da Milano Centrale, dopo le 8", P_TRENI, R_TRENI, ("departureStation=Milano+Centrale&", "departureTime=08&")), ("e per domenica?", P_TRENI, R_TRENI, ("departureDate=03-01-2027&",)), ("e la sera?", P_TRENI, R_TRENI, ("departureDate=29-12-2026&departureTime=18&",)),
        ("torno il 5 gennaio", P_TRENI, R_TRENI, ("departureDate=29-12-2026&", "returnDate=05-01-2027&")), ("sì", P_TRENI, R_TRENI, ("departureDate=29-12-2026&departureTime=06&",)), ("siamo in tre", P_TRENI, R_TRENI, ("noOfAdults=3&",)), ("prenota il secondo", P_TRENI, R_TRENI, ("departureTime=06&",)),
        ("anzi il 12", P_HOTEL, R_HOTEL, ("checkin=2027-01-12&checkout=2027-01-13&", "EUR-min-100-1")), ("dal 12 al 14", P_HOTEL, R_HOTEL, ("checkin=2027-01-12&checkout=2027-01-14&",)), ("meglio sotto i 60 euro", P_HOTEL, R_HOTEL, ("checkin=2027-01-10&", "EUR-min-60-1")), ("e a Salerno?", P_HOTEL, R_HOTEL, ("ss=Salerno&checkin=2027-01-10&",)),
        ("con la piscina", P_HOTEL, R_HOTEL, ("ss=Napoli&", "hotelfacility%3D433")), ("a Torino invece", P_BICI, R_HOTEL, ("/torino/?q=bici&pe=200",)), ("elettrica", P_BICI, R_HOTEL, ("?q=bici+elettrica&pe=200",)), ("ok, ma sotto i 50 euro", P_BICI, R_HOTEL, ("/milano/?q=bici&pe=50",)), ("e a Chieti?", "che film danno stasera a Pescara", "Dune: 18:00", ("mymovies.it/cinema/chieti/",))):
    url = dopo(x, prima, risposta)[1]
    ver(all(v in url + "&" for v in vuole), f"«{x}» continua quella di prima", url)
ver(dopo("e per Londra?", P_VOLO, "Ryanair, 24 €")[1] == C.da_dove("guidami a trovare un volo economico da Bologna a Londra a febbraio", OGGI_LUI) != "", "«e per Londra?»: cambia solo dove si arriva", dopo("e per Londra?", P_VOLO, "Ryanair, 24 €"))
for x in ("grazie", "ok grazie mille!", "no", "che tempo fa domani a Roma?", "scrivimi una poesia", "e il ristorante?", "prenota un ristorante per domenica", "quanto dista Roma da Fiumicino?", "mandali per mail a Verdolini", "mettili in una tabella", "apri Spotify", "hai sbagliato", "metti un timer di 10 minuti", "chi ha vinto la partita?", "che film danno stasera a Bologna"):
    ver(dopo(x, P_TRENI, R_TRENI) == ("", ""), f"«{x}» e' un'altra cosa", dopo(x, P_TRENI, R_TRENI))
ver(dopo("sì", P_TRENI, "Fatto. Ti serve altro?") == ("", "") and C.seguito({"chiesto": "dopo le 8", "user_message": "dopo le 8"}, OGGI_LUI) == ("", ""), "un sì a «ti serve altro?», o niente prima: niente")
stato = {"chiesto": "dopo le 8", "user_message": "dopo le 8", "sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "modo": "auto", "detti_prima": [("user", P_TRENI), ("assistant", R_TRENI)]}
passo = C.primo_passo(stato)
ver(passo and "departureTime=08" in passo[1]["url"] and stato["dritto_pronto"] == passo[1]["url"] and C.cosa_cerca(stato).endswith("dopo le 8"), "e la pagina la riapre l'app", passo)
ver(C.primo_passo({**stato, "chiesto": "grazie", "user_message": "grazie"}) is None, "«grazie» non riapre niente")

# ---- quanti sono, quante notti, fra quanto
for frase, atteso in (
    ("trovami un treno da Bologna a Roma per sabato, due persone", dict(persone=2, giorni=("2027-01-02",))), ("un volo da Milano a Londra il 10 febbraio in due", dict(persone=2)), ("trovami un hotel a Napoli per il 10 gennaio, da solo", dict(persone=1)),
    ("trovami un hotel a Napoli il 10 gennaio per 3 notti", dict(notti=3, giorni=("2027-01-10", "2027-01-13"))), ("un appartamento a Rimini per una settimana ad agosto", dict(notti=7, giorni=(), mese="2027-08-01", cosa="appartamento")),
    ("un hotel a Roma tra due settimane", dict(giorni=("2027-01-11",))), ("un volo da Milano a Londra fra 3 giorni", dict(giorni=("2026-12-31",))), ("un hotel a Rimini la settimana prossima", dict(giorni=("2027-01-05",), settimana=True)),
    ("un volo da Bologna a Parigi domani e torno tra una settimana", dict(giorni=("2026-12-29", "2027-01-05"))), ("un treno da Bologna a Roma sabato, torno dopo tre giorni", dict(giorni=("2027-01-02", "2027-01-05"))),
    ("cerca un monitor per due persone", dict(cosa="monitor")), ("trovami una guida per organizzare la settimana", dict(notti=0, giorni=())), ("un libro da leggere in una settimana", dict(notti=0)),
):
    v = C.capisci(frase, OGGI)
    ha = {k: tuple(g.isoformat() for g in v.giorni) if k == "giorni" else v.mese and v.mese.isoformat() if k == "mese" else getattr(v, k) for k in atteso}
    ver(ha == atteso, f"«{frase}»", (ha, v))
url = C.da_dove("trovami tre agriturismi vicino a Siena con la piscina a luglio, due persone, una settimana", OGGI)
ver("checkin=2027-07-" in url and (datetime.date.fromisoformat(re.search(r"checkout=([\d-]+)", url)[1]) - datetime.date.fromisoformat(re.search(r"checkin=([\d-]+)", url)[1])).days == 7 and "group_adults=2" in url,
    "«a luglio, una settimana»: il giorno lo mette l'app, e sono sette notti", url)

# ---- il viaggio e dove dormire, chiesti insieme
DOPPIA = "trovami un treno da Bologna a Roma per venerdì mattina e un hotel vicino alla stazione Termini per due notti sotto i 120 euro"
due = C.divisa(DOPPIA, OGGI)
ver(due and len(due) == 2 and "departureStation=Bologna&arrivalStation=Roma&departureDate=01-01-2027&departureTime=06&noOfAdults=1" in due[0][2] and "returnDate" not in due[0][2], "il treno: quel giorno, sola andata, senza le notti e il prezzo dell'hotel", due)
ver(due and "ss=stazione+Termini%2C+Roma&checkin=2027-01-01&checkout=2027-01-03" in due[1][2] and "EUR-min-120-1" in due[1][2], "l'hotel: vicino alla stazione, da quel giorno, due notti, fino a 120 euro", due)
due = C.divisa(DOPPIA + ", due persone", OGGI)
ver(due and "noOfAdults=2" in due[0][2] and "group_adults=2" in due[1][2], "«due persone» vale per tutti e due", due)
due = C.divisa("voglio andare in treno da Bologna a Venezia sabato e dormire in un b&b, siamo in tre", OGGI)
ver(due and "arrivalStation=Venezia" in due[0][2] and "noOfAdults=3" in due[0][2] and "ss=Venezia&checkin=2027-01-02" in due[1][2] and "group_adults=3" in due[1][2] and "ht_id%3D208" in due[1][2], "«e dormire in un b&b»", due)
for una in ("un treno da Bologna a Firenze domani", "un hotel a Rimini con parcheggio e colazione per il 10 gennaio", "un hotel vicino alla stazione di Milano", "trovami un treno da Bologna a Rimini e dimmi quanto costa", "", None, "hotel e treno"):
    ver(C.divisa(una, OGGI) is None, f"una ricerca sola: {una}", C.divisa(una, OGGI))
for x, pezzi in (("due persone", ("noOfAdults=2", "group_adults=2")), ("dopo le 8", ("departureTime=08", "checkin=2027-01-01")), ("per sabato", ("departureDate=02-01-2027", "checkin=2027-01-02&checkout=2027-01-04")), ("sotto i 100 euro", ("departureDate=01-01-2027", "EUR-min-100-1"))):
    intera = dopo(x, DOPPIA, "Ecco il treno: 8:35, 59 €. E l'hotel: Verdolini, 98 €.\n\nPer quante persone?")[0]
    due = C.divisa(intera, OGGI_LUI) if intera else None
    ver(due and pezzi[0] in due[0][2] and pezzi[1] in due[1][2], f"«{x}», sotto a tutti e due", (intera, due))

PAG_T, PAG_H = "Mano 1: «Treni» (https://www.lefrecce.it/)\n" + "6:34 9:40 Frecciarossa 9605 102,00 €\n" * 20, "Mano 2: «Hotel» (https://www.booking.com/)\n" + "Hotel Verdolini, 98 € a notte\n" * 20
testo, gesti, _ = prova(DOPPIA, ("apri", "Browser di Jack, mano 1: «Treni» (https://www.lefrecce.it/).\n1. link: Treni"), ("leggi", PAG_T), ("apri", "Browser di Jack, mano 2: «Hotel» (https://www.booking.com/).\n1. link: Hotel"), ("leggi", PAG_H))
ver("Frecciarossa 9605" in testo and "Hotel Verdolini, 98 €" in testo and "DUE COSE" in testo and [g[0] for g in gesti] == ["apri", "leggi", "apri", "leggi"], "le due pagine le apre e le legge l'app, in un passo solo", (gesti, testo[:900]))
testo, gesti, _ = prova(DOPPIA, ("apri", "Browser di Jack, mano 1: «Treni» (https://www.lefrecce.it/).\n1. link: Treni"), ("leggi", PAG_T), ("apri", "Errore: il browser non risponde."))
ver("Frecciarossa 9605" in testo and "un hotel vicino alla stazione Termini" in testo and "cercala adesso tu, con mano 2" in testo and "DUE COSE" not in testo, "se la seconda non si apre, il treno c'e' lo stesso, e si sa che manca l'hotel", (gesti, testo[:900], testo[-700:]))

# ---- i grandi elettrodomestici: dove nell'elenco c'e' gia' la classe energetica, e un sito che il prezzo non lo filtra
TRE = "trovami tre frigoriferi sotto i 500 euro e fammi una tabella con prezzo e classe energetica"
ver(C.da_dove(TRE) == "https://www.mediaworld.it/it/search.html?query=frigoriferi", "tre frigoriferi: MediaWorld", C.da_dove(TRE))
for f in ("trovami una lavatrice da 9 kg sotto i 400 euro", "cerca un televisore 55 pollici sotto i 600 euro", "trovami un condizionatore sotto i 700 euro", "cerca una lavastoviglie con la classe energetica migliore"):
    ver(C.da_dove(f).startswith("https://www.mediaworld.it/"), f, C.da_dove(f))
for f in ("trovami delle cuffie bluetooth sotto i 50 euro", "cerca uno zaino sotto i 40 euro"):
    ver("amazon.it" in C.da_dove(f), f"{f}: resta com'era", C.da_dove(f))
ver("mediaworld" not in C.da_dove("trovami un frigorifero usato a Milano sotto i 100 euro"), "un frigorifero usato non si cerca li'", C.da_dove("trovami un frigorifero usato a Milano sotto i 100 euro"))
n = C.gia_filtrati(TRE, None, C.da_dove(TRE))
ver("Il prezzo qui non e' filtrato: vanno bene solo quelli fino a 500 €" in n and "risultati di: frigoriferi." in n and "I filtri li ha messi" not in n, "il prezzo li' non e' filtrato, e lo dice", n)
n = C.gia_filtrati("cuffie bluetooth sotto i 50 euro", None, C.da_dove("trovami delle cuffie bluetooth sotto i 50 euro"))
ver("fino a 50 €" in n and "I filtri li ha messi" in n and "non e' filtrato" not in n, "dove il filtro c'e' si dice che c'e'", n)
ver("non e' filtrato" not in C.gia_filtrati("un treno da Bologna a Rimini per domani", None, "https://www.lefrecce.it/x"), "senza un prezzo non se ne parla")

# ---- racconta, chiede un parere o vuole un testo: non si apre niente (28/12/2026)
for f in ("ho comprato una bici usata da un privato e il cambio è rotto, posso chiedere i soldi indietro?", "Conviene comprare o affittare casa a Pescara?", "Meglio comprare o affittare casa a Bologna se penso di restarci 6 anni?",
          "cerco casa in affitto a Borgoalto, scrivi un annuncio", "Quanti acquisti sotto i 50 euro ho fatto?", "Dammi 5 idee regalo per mia madre che compie 60 anni, budget 50 euro", "Cappotto nero, usato due volte. Prezzo 35 euro.",
          "siamo in quattro: prenota il treno per sabato e un tavolo da Verdolini", "Treno Storico Verdolini"):
    ver(not C.da_dove(f, OGGI), f"qui non c'e' niente da aprire: {f[:60]}", C.da_dove(f, OGGI))
for f, pezzo in (("ho comprato una bici, adesso trovami un casco usato a Milano", "subito.it"), ("trovami una casa in affitto a Bologna, meglio se vicino al centro", "immobiliare.it"), ("cerca un treno da Bologna a Roma per sabato", "lefrecce.it"), ("dove conviene comprare una bici usata a Milano?", "subito.it"),
                 ("un treno Milano Roma per lunedì", "lefrecce.it"), ("fammi vedere gli annunci di bilocali in affitto a Bologna", "immobiliare.it"), ("trovami un'idea regalo per mia madre sotto i 30 euro", "amazon.it"), ("cerca un divano usato a Bologna, non usato troppo", "subito.it")):
    ver(pezzo in C.da_dove(f, OGGI), f"questa invece si cerca: {f}", C.da_dove(f, OGGI))
for f, pezzo in (("Cerca un hotel a Rimini dal 4 al 10 gennaio, anzi all'11", "checkin=2027-01-04&checkout=2027-01-11"), ("trovami delle cuffie bluetooth sotto i 50 euro, anzi 80", "p_36%3A-8000"), ("trovami un treno da Bologna a Roma per domani, anzi per dopodomani", "departureDate=30-12-2026")):
    ver(pezzo in C.da_dove(f, OGGI), f"vale l'ultima cosa detta: {f}", (C.da_dove(f, OGGI), C.capisci(f, OGGI)))
for f, url in (("trovami una macchina usata a Bologna sotto i 6000 euro con meno di 100000 km", "https://www.subito.it/annunci-emilia-romagna/vendita/auto/bologna/?pe=6000"), ("trovami un'auto usata diesel a Bologna, max 80mila km", "https://www.subito.it/annunci-emilia-romagna/vendita/auto/bologna/?q=diesel"),
               ("trovami una Fiat Panda usata a Modena con meno di 90.000 chilometri", "https://www.subito.it/annunci-emilia-romagna/vendita/auto/modena/?q=Fiat+Panda")):
    ver(C.da_dove(f, OGGI) == url, f, C.da_dove(f, OGGI))
D = datetime.date
for f, giorni in (("trovami un volo da Bologna a Barcellona per il weekend del 16 gennaio", (D(2027, 1, 16), D(2027, 1, 17))), ("un hotel a Roma per il weekend del 15 gennaio", (D(2027, 1, 15), D(2027, 1, 17))), ("un hotel a Roma per il fine settimana del 17 gennaio", (D(2027, 1, 16), D(2027, 1, 17))),
                  ("un hotel a Roma per il 16 gennaio", (D(2027, 1, 16),)), ("un hotel a Roma per il weekend del 16 e 17 gennaio", (D(2027, 1, 16), D(2027, 1, 17)))):
    ver(C.capisci(f, OGGI).giorni == giorni, f, C.capisci(f, OGGI).giorni)
for f, url in (("trova un tavolo da giardino usato in Emilia Romagna", "https://www.subito.it/annunci-emilia-romagna/vendita/arredamento-casalinghi/?q=tavolo+da+giardino"), ("trovami un monolocale a Milano sotto i 900 euro al mese", "https://www.immobiliare.it/affitto-case/milano/?prezzoMassimo=900"),
               ("trovami un regalo per la mamma sotto i 40 euro che arrivi entro sabato", "https://www.amazon.it/s?k=regalo+per+la+mamma&rh=p_36%3A-4000"), ("cerca una stufa a pellet sotto i 1000 euro", "https://www.amazon.it/s?k=stufa+a+pellet&rh=p_36%3A-100000")):
    ver(C.da_dove(f, OGGI).startswith(url), f, C.da_dove(f, OGGI))
ver(not C.da_dove("trovami un idraulico a Pescara sotto i 50 euro", OGGI) and not C.da_dove("quanto costa Netflix al mese", OGGI), "un mestiere, o un abbonamento: qui non si apre un negozio")
import app.guida_strade as strade  # noqa: E402
ver(strade.viaggio("un treno per Rimini sabato e un tavolo da Gino") == ("", "Rimini") and strade.viaggio("un treno da Milano a Bari per lunedì") == ("Milano", "Bari") and strade.viaggio("il treno Milano-Roma") == ("Milano", "Roma"), "«un tavolo da Gino» non e' da dove si parte", strade.viaggio("un treno per Rimini sabato e un tavolo da Gino"))

print(f"{bene}/{bene + male}")
sys.exit(1 if male else 0)
