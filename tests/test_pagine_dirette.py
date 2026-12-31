"""«Un hotel a Rimini», «un bilocale a Bari sotto i 700 euro»: la pagina coi prezzi la apre il server da solo, e all'AI arriva un elenco gia' pronto (app/pagine_dirette.py, 31/12/2026).

Con l'indirizzo sbagliato arrivano i prezzi di un'altra citta', e una parola in piu' nell'indirizzo racconta a un sito di fuori i fatti di chi scrive. Le pagine qui sono finte, fatte come quelle vere di momondo.it e di casa.it,
coi nomi inventati. Senza AI, senza rete."""
from richiesta_intera import esci, oggi_e, ver  # noqa: I001 - per primo: svuota le chiavi

import asyncio
import re
import time

from app import pagine_dirette, treni_diretti, webpage

oggi_e(2026, 12, 31, 12)   # un giovedi', a mezzogiorno
pagine_dirette.ACCESE = True
MM, CASA = "https://www.momondo.it/hotel/", "https://www.casa.it/"
MENU = ["Vai al contenuto principale", "Voli", "Soggiorni", "Noleggio auto", "Pacchetti vacanze", "Fai piani con l'AI", "Wishlist", "Trips", "Italiano", "Cerca un Paese o una lingua", "Australia (English)", "Belgique (Français)", "België (Nederlands)", "Brasil (Português)", "Canada (English)", "Canada (Français)"]


def alberghi(citta, *voci, provincia=""):
    """Una pagina di momondo.it: di ogni albergo il nome, l'indirizzo, il voto e il prezzo, uno per riga."""
    righe = [f"Hotel a {citta} a partire da 23 € - Trova hotel economici con momondo", *MENU, f"{citta}: hotel", f"Hotel a {citta}, Italia", "Prezzo", "23 €", "160 €", "Recensioni", "0+", "9+", f"Hotel con miglior rapporto qualità-prezzo a {citta}"]
    for nome, via, voto, soldi in voci:
        righe += [nome, ", ".join(x for x in (via, citta, provincia or citta, "Italia") if x), voto, f"{soldi} €", "Vedi offerta", "168259"]
    return "\n".join([*righe, "Espandi", "Hotel con il prezzo più basso | 23 €", f"Una camera di hotel a {citta} costerà circa 219 € a notte."])


def case(citta, *voci, che="Bilocali in affitto"):
    """Una pagina di casa.it: una cella per riga, «€», «420», «50», «m²», «2», «local», «i». Senza i metri e' una pubblicita'."""
    righe = [f"{che} a {citta} - Casa.it", "Menu", "Pubblica annuncio", "GRATIS", "Accedi", "Trova agenzia", "Casa.it", f"{citta} (prov.)", "Salva ricerca", "Prezzo - dal più basso"]
    for nome, zona, soldi, metri, locali, bagni, piano in voci:
        celle = (str(metri), "m²", str(locali), "local", "ei"[locali > 1], str(bagni), "bagn", "oi"[bagni > 1]) if metri else ()
        righe += [x for x in ("Silver", "1", "/", "19", nome, zona, "€", soldi, *celle, piano, "Luminoso, a due passi dal porto, da 90 euro di condominio.", "Espandi", "Inserzionista privato", "Contatta") if x]
    return "\n".join([*righe, "Fatti aiutare nella tua ricerca", "Agenzia Salsedine", "Vedi tutti gli immobili"])


RIMINI = alberghi("Rimini", ("Hotel Salsedine", "Viale Aurora 12", "7,7", 34), ("Pensione Onda", "Via del Molo, 7", "8,8", 47), ("Hotel Nebbia", "Via Sale 3", "6,9", 19), ("Albergo Cometa", "", "10,0", 29),
                  ("Hotel Salsedine", "Viale Aurora 12", "7,7", 34), ("Hotel Scoglio", "Viale Rimini 4", "7,0", 40), ("Grand Hotel Fanale", "Piazza Onda 1", "9,1", "1.250"))
BARI = case("Bari", ("Bilocale in Via del Molo 16", "Borgo Sale", "420", 50, 2, 1, "seminterrato"), ("Bilocale in Via Cometa 3", "Porto Aurora", "720", 55, 2, 1, "2° piano"), ("Casa indipendente in Vico Onda 5", "Borgo Sale, Molo Nuovo", "700", 60, 2, 2, ""),
            ("Case nuove Salsedine", "", "500", 0, 0, 0, ""), ("Bilocale in Via del Molo 16", "Borgo Sale", "420", 50, 2, 1, "seminterrato"), ("Bilocale in Via Scoglio 8", "", "650", 45, 2, 1, "1° piano"), ("Trilocale in Via Nebbia 2", "Porto Aurora", "1.100", 80, 3, 1, "piano terra"))
IN_VENDITA = case("Bologna", ("Trilocale in Via Aurora 9", "Borgo Sale", "285.000", 90, 3, 2, "3° piano"), ("Trilocale in Via Fanale 1", "Molo Nuovo", "320.000", 95, 3, 2, "1° piano"), ("Attico in Via Cometa 7", "Borgo Sale", "300.000", 88, 3, 1, "ultimo piano"),
                  ("Appartamento in Via Onda 4", "Molo Nuovo", "199.000", 70, 3, 1, "piano rialzato"), che="Trilocali in vendita")
PAGINE = {MM + "rimini": RIMINI, CASA + "affitto/residenziale/bilocali/bari/": BARI, CASA + "vendita/residenziale/trilocali/bologna/": IN_VENDITA}
TRENO = {"titolo": "Treni diretti da Lecce a Rimini", "url": "https://www.e656.net/orario/collegamenti/lecce/rimini.html", "testo": "", "elenco": "06:05 → 12:10 | 6 h 05 min | Frecciarossa 8810"}
CHIESTE, TUTTE, TRENI, IL_TRENO = [], [], [], [None]


async def leggi_pagina(url, *_a):
    """Tiene quello che gli si chiede. Una pagina puo' essere un errore, o (i secondi che ci mette, il testo)."""
    CHIESTE.append(url), TUTTE.append(url)
    p = PAGINE.get(url.split("?")[0], "")
    if isinstance(p, Exception):
        raise p
    if isinstance(p, tuple):
        await asyncio.sleep(p[0])
        return p[1]
    return p


async def un_treno(domanda, *_a):   # quelli veri hanno la loro prova
    TRENI.append(domanda)
    if isinstance(IL_TRENO[0], Exception):
        raise IL_TRENO[0]
    return IL_TRENO[0]


webpage.leggi_pagina, treni_diretti.trova = leggi_pagina, un_treno
webpage._cliente = None   # chi prova a uscire da un'altra parte cade qui


def trova(domanda, consentiti=None):
    CHIESTE.clear(), TRENI.clear()
    return asyncio.run(pagine_dirette.trova(domanda, consentiti))


def una(domanda):
    return (trova(domanda) or [dict.fromkeys(("titolo", "url", "testo", "elenco"), "")])[0]


def righe(domanda):
    """L'elenco, una riga per ogni albergo o casa."""
    return [r.strip() for r in una(domanda)["elenco"].split("\n") if r]


# ---- 1. che cosa vuole, e la pagina giusta: la citta', il prezzo, affitto o vendita, quante stanze
for t, giusto in {
    "trovami un hotel a Rimini il 2 gennaio": MM + "rimini",
    "mi trovi un albergo economico a Firenze per domani?": MM + "firenze",
    "cheap hotel in Rome from January 10 to January 12": MM + "roma",
    "quanto costa un b&b a Lecce?": MM + "lecce",
    "dove dormire a La Spezia stanotte": MM + "la-spezia",
    "un hotel a L'Aquila": MM + "laquila",
    "un hotel a Cortina d'Ampezzo sotto i 150 euro": MM + "cortina-dampezzo",
    "un albergo a Reggio Emilia": MM + "reggio-nellemilia",
    "un b&b a Reggio nell'Emilia sotto i 60 euro": MM + "reggio-nellemilia",
    "hotel a Reggio Calabria": MM + "reggio-calabria",
    "un bilocale a Bari in affitto sotto i 700 euro": CASA + "affitto/residenziale/bilocali/bari/?priceMax=700",
    "trilocale in vendita a Bologna sotto i 300 mila euro": CASA + "vendita/residenziale/trilocali/bologna/?priceMax=300000",
    "un appartamento in affitto a Torino fra 400 e 600 euro": CASA + "affitto/residenziale/torino/?priceMin=400&priceMax=600",
    "casa in vendita a La Spezia oltre 100 mila euro": CASA + "vendita/residenziale/la-spezia/?priceMin=100000",
    "il monolocale in affitto più economico a Milano": CASA + "affitto/residenziale/monolocali/milano/?sortType=price_asc",
    "appartamento 3 locali da comprare a L'Aquila": CASA + "vendita/residenziale/trilocali/l-aquila/",
    "vorrei comprare un quadrilocale a San Benedetto del Tronto": CASA + "vendita/residenziale/quadrilocali/san-benedetto-del-tronto/",
    "una stanza in affitto a Bologna sotto i 400 euro": CASA + "affitto/stanze/bologna/?priceMax=400",
    # il nome di una persona non e' una citta' (31/12/2026: «momondo.it/hotel/ines»)
    "trova a Ines un hotel a Rimini": MM + "rimini",
    "consiglia a Ines un hotel a Rimini": MM + "rimini",
    "affitto a Fulvio Verdolini un bilocale a Bari": CASA + "affitto/residenziale/bilocali/bari/",
    "dì a Fulvio Verdolini che cerco un bilocale in affitto a Bari": CASA + "affitto/residenziale/bilocali/bari/",
    "cerco per mia madre un hotel a Rimini, poi dillo a Ines": MM + "rimini",
    "cerco per mia madre un hotel a Rimini, vengo da Lecce": MM + "rimini",
    # quello che racconta non e' una condizione, e in due non lo e' nemmeno quella
    "domani sono a Milano per lavoro, trovami un hotel economico": MM + "milano",
    "arrivo a Rimini domani trovami un hotel sotto 80 euro": MM + "rimini",
    "un hotel a Rimini per due persone": MM + "rimini",
    "siamo in due, trovami un hotel a Rimini": MM + "rimini",
    "cerco un bilocale in affitto a Bari, adesso siamo in hotel": CASA + "affitto/residenziale/bilocali/bari/",
    # i paesi che l'app non conosce, e quelli che nel nome hanno «mare», «terme», «lago»
    "un hotel a Polignano a Mare": MM + "polignano-a-mare",
    "un hotel ad Abano Terme": MM + "abano-terme",
    "un hotel a Castiglione del Lago": MM + "castiglione-del-lago",
    "un bilocale in affitto a Casarano sotto i 400 euro": CASA + "affitto/residenziale/bilocali/casarano/?priceMax=400",
    # quante stanze, e che cos'e' un alloggio
    "un appartamento di tre stanze in affitto a Bari sotto i 700 euro": CASA + "affitto/residenziale/trilocali/bari/?priceMax=700",
    "appartamento tre locali in affitto a Bari": CASA + "affitto/residenziale/trilocali/bari/",
    "un alloggio in affitto a Torino sotto i 600 euro": CASA + "affitto/residenziale/torino/?priceMax=600",
    "un bed and breakfast a Lecce": MM + "lecce",
    "hotel en Roma para mañana por la noche": MM + "roma",
    "un treno da Lecce a Rimini il 2 gennaio e un hotel a Rimini": MM + "rimini",
}.items():
    trova(t)
    ver(pagine_dirette.serve(t) and CHIESTE == [giusto], f"«{t}»", CHIESTE)
for t in ("un hotel per cani a Rimini", "un hotel con la piscina a Rimini", "un albergo vicino alla stazione di Bologna", "un hotel a 4 stelle a Roma", "un bilocale arredato in affitto a Bari",   # la pagina non lo sa dire
          "trovami un hotel", "un bilocale in affitto sotto i 700 euro",   # la citta' non l'ha detta
          "un appartamento a Bologna", "un bilocale in affitto o in vendita a Bari",   # da affittare o da comprare?
          "quanto pago di mutuo per una casa a Bari da 200 mila euro?", "disdetta del contratto di affitto a Lecce", "cerco lavoro in un hotel a Rimini", "ho comprato casa a Lecce",
          "affitto a Verdolini un bilocale", "trova a Ines un hotel",   # un nome e basta: niente
          # nessuno cerca una casa o un albergo
          "ho affittato un bilocale a Lecce", "che mutuo posso avere per comprare casa a Lecce?", "quanto costa il notaio per comprare casa a Lecce?", "dove comprare mobili per la casa a Lecce", "affitto auto a Bari", "affitto furgone a Bologna sotto i 50 euro",
          "affitto sala per feste a Lecce", "non riesco a pagare l'affitto a Bologna", "ho prenotato un hotel a Rimini, come ci arrivo?", "com'è l'Hotel Verdolini a Rimini?", "come disdico l'hotel a Rimini?", "hotel in vendita a Rimini", "trovami un bando per l'affitto dei giovani a Bari",
          "una casa in affitto in Francia", "un bilocale in affitto a Londra",   # li' il sito non ha case
          "almeno 3 locali in affitto a Bari", "un trilocale o un quadrilocale in affitto a Bari",   # una pagina sola non basta
          "un hotel per famiglie a Rimini", "hotel pet friendly a Rimini", "un hotel a Rimini che accetti il mio cagnolino", "l'hotel migliore a Rimini", "hotel a Rimini mezza pensione", "case in affitto da privati a Bari", "hotel with pool in Rome", "hotel near the station in Rome",
          "un hotel a Rimini per quattro persone", "siamo in quattro a Rimini, trovami un hotel", "trovami un hotel a Rimini, ho un cane"):
    r = trova(t)
    ver(not r and not CHIESTE and not pagine_dirette.serve(t), f"«{t}»: nessuna pagina", CHIESTE)

# ---- 2. i fatti suoi restano qui: non vanno nell'indirizzo, e nemmeno nel link di Booking che si legge accanto
SUOI = {"ines", "fulvio", "verdolini", "lasciato", "incinta", "diabete", "cassa", "integrazione", "chemioterapia", "password", "salsedine77", "faro", "1200"}
for t, giusto in {
    "mi ha lasciato Fulvio Verdolini, cerco un bilocale in affitto a Bari sotto i 700 euro": CASA + "affitto/residenziale/bilocali/bari/?priceMax=700",
    "un bilocale per Fulvio Verdolini in affitto a Bari sotto i 700 euro": CASA + "affitto/residenziale/bilocali/bari/?priceMax=700",
    "un bilocale in affitto a Bari per me e Ines, sono in cassa integrazione e prendo 1200 euro al mese": CASA + "affitto/residenziale/bilocali/bari/",
    "un hotel a Rimini il 2 gennaio, mia moglie Ines è incinta": MM + "rimini",
    "un hotel per mio padre Fulvio, che ha il diabete, a Rimini": MM + "rimini",
    "sono Ines Verdolini e ho il diabete: un hotel a Rimini sotto i 60 euro": MM + "rimini",
    "abito in via del Faro 7, cerco un hotel a Rimini per Fulvio che fa la chemioterapia": MM + "rimini",
    "la mia password è salsedine77, un hotel a Rimini": MM + "rimini",
}.items():
    r = trova(t)
    esce = set(re.findall(r"[^\W_]+", " ".join([*CHIESTE, *(x[k] for x in r for k in ("titolo", "url", "testo"))]).lower()))
    ver(r and CHIESTE == [giusto] and not esce & SUOI, f"«{t}»", (CHIESTE, esce & SUOI))

# ---- 3. gli alberghi: nome, voto, prezzo e via, i meno cari per primi
r = righe("trovami un hotel a Rimini il 2 gennaio")
ver(r == ["Albergo Cometa | voto 10,0 su 10 | da 29 € a notte", "Hotel Salsedine | voto 7,7 su 10 | da 34 € a notte | Viale Aurora 12", "Hotel Scoglio | voto 7,0 su 10 | da 40 € a notte | Viale Rimini 4",
          "Pensione Onda | voto 8,8 su 10 | da 47 € a notte | Via del Molo, 7", "Grand Hotel Fanale | voto 9,1 su 10 | da 1.250 € a notte | Piazza Onda 1"], "ognuno una volta sola, dal voto 7 in su", r)
x = una("trovami un hotel a Rimini il 2 gennaio")
ver(x["titolo"] == "Alberghi a Rimini" and x["url"] == MM + "rimini" and "ss=Rimini&checkin=2027-01-02&checkout=2027-01-03" in x["testo"], "accanto c'e' il link di Booking, con la citta' e quella notte", x)
r = righe("un hotel a Rimini sotto i 40 euro")
ver([y.split(" | ")[0] for y in r] == ["Albergo Cometa", "Hotel Salsedine", "Hotel Scoglio"], "sotto i 40 euro: 47 e 1.250 restano fuori, 40 no", r)
r = righe("un hotel a Rimini oltre 40 euro")
ver([y.split(" | ")[0] for y in r] == ["Hotel Scoglio", "Pensione Onda", "Grand Hotel Fanale"], "oltre 40 euro: 29 e 34 restano fuori", r)
for t, notti in (("un hotel a Rimini per capodanno", "checkin=2026-12-31&checkout=2027-01-01"), ("un albergo a Rimini per l'epifania sotto i 200 euro", "checkin=2027-01-06"), ("hotel a Rimini a ferragosto", "checkin=2027-08-15")):
    x = una(t)
    ver("Hotel Salsedine | voto 7,7 su 10 | Viale Aurora 12" in x["elenco"] and "€" not in x["elenco"] and "prezzi salgono" in x["testo"] and notti in x["testo"], f"«{t}»: gli alberghi si', i prezzi no", x)
QUANTI = pagine_dirette.RIGHE
PAGINE[MM + "lecce"] = alberghi("Lecce", *((f"B&B Cometa {n}", f"Via del Molo {n}", "8,1", 100 - n) for n in range(1, QUANTI + 5)), provincia="Provincia di Lecce")
r = righe("un b&b a Lecce")
ver(len(r) == QUANTI and r[0] == f"B&B Cometa {QUANTI + 4} | voto 8,1 su 10 | da {96 - QUANTI} € a notte | Via del Molo {QUANTI + 4}" and "da 95 €" in r[-1], f"quattro di troppo: i {QUANTI} che costano meno", r)
PAGINE[MM + "reggio-nellemilia"] = alberghi("Reggio nell'Emilia", ("Hotel Onda", "Via Aurora 1", "8,0", 60), ("Hotel Sale", "Via Aurora 2", "8,0", 61), ("Hotel Molo", "Via Aurora 3", "8,0", 62))
ver([y.split(" | ")[0] for y in righe("un albergo a Reggio Emilia")] == ["Hotel Onda", "Hotel Sale", "Hotel Molo"], "Reggio Emilia: quel sito la chiama Reggio nell'Emilia, ed e' lei")

# ---- 4. le case: dove, quanto al mese, i metri, i locali, i bagni e il piano
r = righe("un bilocale a Bari in affitto sotto i 700 euro")
ver(r == ["Bilocale in Via del Molo 16 (Borgo Sale) | 420 € al mese | 50 m² | 2 locali | 1 bagno | seminterrato", "Casa indipendente in Vico Onda 5 (Borgo Sale, Molo Nuovo) | 700 € al mese | 60 m² | 2 locali | 2 bagni",
          "Bilocale in Via Scoglio 8 | 650 € al mese | 45 m² | 2 locali | 1 bagno | 1° piano"], "una volta sola, senza la pubblicita', e quelle sopra ai 700 euro restano fuori", r)
r = righe("un bilocale in affitto a Bari oltre 650 euro")
ver([y.split(" | ")[1] for y in r] == ["720 € al mese", "700 € al mese", "650 € al mese", "1.100 € al mese"], "oltre 650 euro: quella da 420 resta fuori", r)
r, x = righe("trilocale in vendita a Bologna sotto i 300 mila euro"), una("trilocale in vendita a Bologna sotto i 300 mila euro")
ver(r == ["Trilocale in Via Aurora 9 (Borgo Sale) | 285.000 € | 90 m² | 3 locali | 2 bagni | 3° piano", "Attico in Via Cometa 7 (Borgo Sale) | 300.000 € | 88 m² | 3 locali | 1 bagno | ultimo piano",
          "Appartamento in Via Onda 4 (Molo Nuovo) | 199.000 € | 70 m² | 3 locali | 1 bagno | piano rialzato"], "in vendita: niente «al mese», e quella da 320.000 resta fuori", r)
ver(x["titolo"] == "Case in vendita a Bologna" and "fino a 300.000 €" in x["testo"], "e lo dice", x)
PAGINE[CASA + "affitto/stanze/bologna/"] = case("Bologna", *((f"Stanza in Via Aurora {n}", "Borgo Sale", str(300 + n), 14, 1, 1, "") for n in range(1, QUANTI + 4)), che="Stanze in affitto")
r = righe("una stanza in affitto a Bologna")
ver(len(r) == QUANTI and r[0] == "Stanza in Via Aurora 1 (Borgo Sale) | 301 € al mese | 14 m² | 1 locale | 1 bagno" and f"Aurora {QUANTI} " in r[-1], f"tre di troppo: le prime {QUANTI}", r)

# ---- 5. quando non deve dare niente, e nemmeno cadere
DI_RIMINI, DI_BARI, ATTESA = "un hotel a Rimini", "un bilocale in affitto a Bari", pagine_dirette.ATTESA
TRE = (("Hotel Onda", "Via Aurora 1", "8,0", 60), ("Hotel Sale", "Via Aurora 2", "8,0", 61), ("Hotel Molo", "Via Aurora 3", "8,0", 62))
for dove, t, pagina, che in ((MM + "rimini", DI_RIMINI, alberghi("Riccione", *TRE, provincia="Rimini"), "e' quella di Riccione, che e' in provincia di Rimini"), (MM + "reggio-nellemilia", "un albergo a Reggio Emilia", alberghi("Reggio Calabria", *TRE), "e' quella dell'altra Reggio"),
                             (CASA + "affitto/residenziale/bilocali/bari/", DI_BARI, BARI.replace("Bari", "Lecce"), "e' quella di Lecce"), (MM + "rimini", DI_RIMINI, alberghi("Rimini", *TRE[:2]), "ha due alberghi soli"), (MM + "rimini", DI_RIMINI, "", "e' vuota"), (MM + "rimini", DI_RIMINI, None, "non e' nemmeno un testo"),
                             (MM + "rimini", DI_RIMINI, webpage.LetturaLinkError("la pagina ha risposto con errore 403."), "e' chiusa"), (CASA + "affitto/residenziale/bilocali/bari/", DI_BARI, RuntimeError("rete"), "cade in un altro modo")):
    com_era, PAGINE[dove] = PAGINE[dove], pagina
    ver(trova(t) == [] and CHIESTE == [dove], f"la pagina {che}: niente", CHIESTE)
    PAGINE[dove] = com_era
pagine_dirette.ATTESA, PAGINE[MM + "rimini"], inizio = 0.05, (5, RIMINI), time.monotonic()
ver(trova(DI_RIMINI) == [] and time.monotonic() - inizio < 2, "una pagina lenta: non si aspetta", time.monotonic() - inizio)
pagine_dirette.ATTESA, PAGINE[MM + "rimini"] = ATTESA, RIMINI
for siti, si in ((["ansa.it"], False), (["casa.it"], False), (["mondo.it"], False), (["ansa.it", "momondo.it"], True), (["https://www.Momondo.it/"], True), ([], True)):
    r = trova(DI_RIMINI, siti)
    ver(bool(r) == bool(CHIESTE) == si and bool(TRENI) == (not siti), f"i siti che ha scelto sono {siti}: gli alberghi {'si' if si else 'no'}", (r, CHIESTE, TRENI))
pagine_dirette.ACCESE = False
for t in (DI_RIMINI, DI_BARI):
    ver(trova(t) == [] and not CHIESTE and not TRENI, f"«{t}», spente con JACK_PAGINE_DIRETTE=0: non si apre niente", (CHIESTE, TRENI))
pagine_dirette.ACCESE = True
for enorme in (f"{DI_RIMINI} " * 17_000, DI_BARI + "\n" + "a 700 euro, " * 25_000):
    inizio = time.monotonic()
    ver(not pagine_dirette.serve(enorme) and trova(enorme) == [] and time.monotonic() - inizio < 1, f"{len(enorme)} caratteri incollati: niente, e subito", time.monotonic() - inizio)
for t in (None, "", "   ", 7, ["un hotel a Rimini"]):
    ver(not pagine_dirette.serve(t) and trova(t) == [] and not CHIESTE, f"al posto della domanda {t!r}: niente", CHIESTE)

# ---- 6. l'albergo e il treno insieme: se uno non si legge resta l'altro
IL_TRENO[0] = TRENO
ver([x["titolo"] for x in trova(DI_RIMINI)] == ["Alberghi a Rimini", TRENO["titolo"]] and TRENI == [DI_RIMINI], "tutti e due, e al treno arriva la domanda com'e'", TRENI)
for pagina, che in ((RuntimeError("rete"), "non si apre"), ("", "e' vuota"), ((5, RIMINI), "e' lenta")):
    pagine_dirette.ATTESA, PAGINE[MM + "rimini"] = 0.05, pagina
    ver(trova(DI_RIMINI) == [TRENO], f"la pagina degli alberghi {che}: il treno resta")
pagine_dirette.ATTESA, PAGINE[MM + "rimini"] = ATTESA, RIMINI
t = "treno da Lecce a Rimini il 2 gennaio"
ver(pagine_dirette.serve(t) and trova(t) == [TRENO] and not CHIESTE, "solo il treno: nessun albergo", CHIESTE)
IL_TRENO[0], PAGINE[MM + "rimini"] = RuntimeError("rete"), RuntimeError("rete")
ver(trova(DI_RIMINI) == [], "cadono tutti e due: niente, e la risposta va avanti")
IL_TRENO[0], PAGINE[MM + "rimini"] = None, RIMINI
ver([x["titolo"] for x in trova(DI_BARI)] == ["Case in affitto a Bari"], "il treno non c'e': la casa resta")

# ---- 7. le parole da cercare dicono meno di quello che ha scritto l'utente: vale la sua frase (DETTO), finche' parlano della stessa cosa
for detto, cerca, giusto in (("mi ha lasciato Fulvio Verdolini, trovami un bilocale in affitto a Bari sotto i 700 euro", "bilocali affitto Bari", CASA + "affitto/residenziale/bilocali/bari/?priceMax=700"),
                             ("un bilocale in affitto a Bari sotto i 700 euro", DI_BARI, CASA + "affitto/residenziale/bilocali/bari/?priceMax=700"), (DI_RIMINI, "un b&b a Lecce", MM + "lecce"),
                             (DI_BARI, DI_RIMINI, MM + "rimini"), ("ciao, come stai?", DI_RIMINI, MM + "rimini"), ("trova a Ines un hotel a Rimini", "hotel Rimini", MM + "rimini"), ("arrivo a Rimini domani trovami un hotel", "Rimini trovami un hotel domani", MM + "rimini"), (f"{DI_BARI} " * 17_000, DI_RIMINI, MM + "rimini")):
    pagine_dirette.DETTO.set(detto)
    trova(cerca)
    ver(CHIESTE == [giusto], f"ha scritto «{detto[:90]}», si cerca «{cerca}»", CHIESTE)
# quello che cerca l'AI e' un'altra citta', o ha perso la condizione che aveva messo lui: la pagina non si apre
for detto, cerca in ((DI_RIMINI, "hotel Lecce"), (DI_RIMINI, "hotel Riccione 2 gennaio"), ("un hotel per cani a Rimini", DI_RIMINI), ("un hotel con la piscina a Rimini", DI_RIMINI), ("trovami un hotel a Rimini, ho un cane", DI_RIMINI)):
    pagine_dirette.DETTO.set(detto)
    trova(cerca)
    ver(not CHIESTE, f"ha scritto «{detto}», si cerca «{cerca}»: nessuna pagina", CHIESTE)
pagine_dirette.DETTO.set("un treno da Lecce a Rimini il 2 gennaio e un hotel a Rimini")
trova("hotel Rimini 2 gennaio")
ver(CHIESTE == [MM + "rimini"] and TRENI == ["un treno da Lecce a Rimini il 2 gennaio e un hotel a Rimini"], "il treno e l'albergo nella stessa frase: tutti e due", (CHIESTE, TRENI))
pagine_dirette.DETTO.set("")
# nei giorni di festa il prezzo «a partire da» non dice niente, anche se la festa l'ha detta con la data
for quando in ("per capodanno", "il 31 dicembre", "dal 31 dicembre al 2 gennaio", "il 31/12", "l'ultimo dell'anno", "il 6 gennaio", "a pasqua", "il 27 marzo", "a ferragosto"):
    r = righe(f"un hotel a Rimini {quando}")
    ver(r and not any("€" in x for x in r), f"«{quando}»: gli alberghi senza prezzo", r)
r = righe("un hotel a Rimini il 9 gennaio")
ver(r and all("€" in x for x in r), "un giorno qualunque: col prezzo", r)
# il treno che solleva un errore non porta via l'albergo
IL_TRENO[0], vecchio = RuntimeError("orario"), IL_TRENO[0]
ver([x["titolo"] for x in trova("un hotel a Rimini")] == ["Alberghi a Rimini"], "il treno cade: l'albergo resta", CHIESTE)
IL_TRENO[0] = vecchio
pagine_dirette.DETTO.set("un hotel a Rimini sotto i 40 euro")
r = righe("hotel a Rimini")
ver([y.split(" | ")[0] for y in r] == ["Albergo Cometa", "Hotel Salsedine", "Hotel Scoglio"], "il prezzo che ha detto lui vale anche se chi cerca lo dimentica", r)
pagine_dirette.DETTO.set("")

# ---- 8. rileggendo il codice (31/12/2026): «casa in affitto a Lecce di Ines Verdolini» apriva .../lecce-di-ines-verdolini/. Nell'indirizzo va un paese che si conosce, intero e da solo: con una persona di mezzo non si apre niente
PAESI = {"Lecce": "lecce", "rimini": "rimini", "San Vito lo Capo": "san-vito-lo-capo", "porto cesareo": "porto-cesareo"}
CHI = ("Ines Verdolini", "ines", "Fulvio Verdolini", "mia zia Ines", "la signora Verdolini")
CODE = ("{c} di {p}", "{c} da {p}", "{c} vicino a {p}", "{c}, di {p}", "{c} dei Verdolini", "{c} {p}", "{c} presso {p}", "{c} dove abita {p}", "{c} nella casa di {p}", "{c} accanto a {p}", "{p}", "{p} a {c}")
storti, viste = [], 0
for cosa in ("casa in affitto a", "un bilocale in vendita a", "hotel a", "trovami un b&b a"):
    for coda in CODE:
        for paese in PAESI:
            for chi in CHI:
                frase, viste = f"{cosa} {coda.format(c=paese, p=chi)}", viste + 1
                if pagine_dirette.serve(frase):
                    trova(frase)
                    storti.append((frase, *CHIESTE))
ver(viste == 960 and not storti, f"{viste} frasi con una persona accanto al paese: non si apre niente", (len(storti), storti[:6]))
storti = []
for cosa, prima in (("casa in affitto a {}", CASA + "affitto/residenziale/"), ("cerco per mia zia Ines una casa in vendita a {}", CASA + "vendita/residenziale/"), ("hotel a {} per me e Fulvio", MM), ("trova a Ines Verdolini un b&b a {}", MM), ("mia sorella cerca una stanza in affitto a {}", CASA + "affitto/stanze/"), ("io e Fulvio Verdolini cerchiamo casa in affitto a {}", CASA + "affitto/residenziale/")):
    for paese, sua in {**PAESI, "san benedetto del tronto": "san-benedetto-del-tronto", "Santa Maria di Leuca": "santa-maria-di-leuca", "Lido di Jesolo": "lido-di-jesolo"}.items():
        trova(cosa.format(paese))
        if CHIESTE != [prima + sua + ("" if prima == MM else "/")]:
            storti.append((cosa.format(paese), *CHIESTE))
ver(not storti, "per chi e' non conta: la pagina di quel paese, scritto anche in minuscolo, e nient'altro", storti)
# in due parole, come si scrive di fretta: il paese senza «a» davanti e' sempre lui
for detto, cerca, giusto in (("hotel Rimini 2 gennaio", DI_RIMINI + " 2 gennaio", MM + "rimini"), ("HOTEL RIMINI", DI_RIMINI, MM + "rimini"), ("hotel porto cesareo", "hotel a Porto Cesareo", MM + "porto-cesareo"), ("affitto Lecce bilocale", "affitto a Lecce bilocale", CASA + "affitto/residenziale/bilocali/lecce/"),
                             ("bilocale affitto Bari", "bilocale in affitto a Bari", CASA + "affitto/residenziale/bilocali/bari/"), ("casa vendita Lecce 100 mq", "casa in vendita a Lecce 100 mq", CASA + "vendita/residenziale/lecce/")):
    pagine_dirette.DETTO.set(detto)
    trova(cerca)
    ver(CHIESTE == [giusto], f"ha scritto «{detto}», si cerca «{cerca}»", CHIESTE)
for detto, cerca in (("hotel Rimini Verdolini", DI_RIMINI), ("hotel Rimini Ines", DI_RIMINI), ("hotel Rimini omicidio", DI_RIMINI), ("affitto Lecce chi paga la caldaia", "casa in affitto a Lecce"), ("casa vendita Lecce Ines Verdolini 100 mq", "casa in vendita a Lecce 100 mq"),
                     ("una casa in affitto a Lecce di Ines Verdolini", "casa in affitto a Lecce"), ("in che hotel a Rimini dorme Fulvio Verdolini?", DI_RIMINI), ("un hotel a Rimini vicino a Ines", DI_RIMINI), ("casa in affitto a Lecce, di mia zia Ines", "case in affitto a Lecce")):
    pagine_dirette.DETTO.set(detto)
    trova(cerca)
    ver(not CHIESTE, f"ha scritto «{detto}», si cerca «{cerca}»: non si apre niente", CHIESTE)
pagine_dirette.DETTO.set("")

# ---- 9. l'elenco solo a chi cerca una casa o un posto per dormire: se resta una parola che non si capisce c'e' la ricerca normale (31/12/2026: «affitto bici a Lecce» apriva le case)
for che, frasi in {
        "affitta un'altra cosa": ("affitto bici a Lecce", "affitto vestito da sposa a Lecce", "utero in affitto a Milano", "affitto gommone a Gallipoli", "affitto sala prove a Bologna", "affittare un pulmino a Bari", "campo da padel in affitto a Lecce", "affitto ombrellone a Rimini"),
        "ha gia' la casa, o la da' lui": ("vorrei mettere in vendita la casa a Lecce", "voglio affittare la casa a Lecce", "affitto la mia casa a Lecce", "fammi un annuncio per affittare casa a Lecce", "metto in affitto un bilocale a Bari, quanto chiedo?"),
        "le spese e la legge": ("casa in affitto a Lecce, chi paga la caldaia?", "in una casa in affitto a Lecce chi paga l'idraulico?", "stanza in affitto a Bologna, il coinquilino non paga", "casa in affitto a Lecce: la caparra me la ridanno?", "affitto a Bologna in nero, che rischio?", "quanta cedolare si paga su una casa in affitto a Bari?"),
        "non e' una casa da abitare": ("casa di riposo a Lecce in affitto", "casa di cura in vendita a Milano", "comprare casa editrice a Milano"),
        "in albergo non ci deve dormire": ("aprire un b&b a Lecce che permessi servono?", "omicidio in hotel a Rimini", "stage in hotel a Rimini", "hotel a Rimini prenotato, che faccio la sera?", "matrimonio in hotel a Lecce", "nome per un b&b a Lecce", "in che hotel dorme il Lecce a Milano?", "incendio in un albergo a Rimini", "cerco lavoro come portiere in un hotel a Rimini"),
        "non si sa bene dove, o in quanti": ("che hotel ci sono a Reggio?", "hotel a Milano due", "hotel a Monopoli o Polignano", "hotel a Rimini per tre", "un hotel in centro", "case in affitto a Roma nord", "hotel a Milano della Fiera", "hotel a Milano Fiera", "un hotel sul lago di Ines Verdolini")}.items():
    storti = [(f, *CHIESTE) for f in frasi if trova(f) or CHIESTE or pagine_dirette.serve(f)]
    ver(not storti, f"{len(frasi)} frasi, {che}: nessuna pagina", storti)
for t, giusto in {
    "dimmi tutti gli hotel a Rimini sotto i 60 euro": MM + "rimini", "mi fai una lista di b&b a Lecce?": MM + "lecce", "un hotel non troppo caro all'Aquila": MM + "laquila", "un albergo a San Vito lo Capo, siamo io e Ines": MM + "san-vito-lo-capo", "sto cercando un hotel a Rimini per sabato, trovamene uno sotto gli 80 euro": MM + "rimini",
    "cerco un hotel a Rimini, che treni ci sono da Bologna?": MM + "rimini", "quanto viene una notte in hotel a Rimini?": MM + "rimini", "suche ein günstiges Hotel in Rom": MM + "roma", "trovami un hotel sul lago di Como per domani": MM + "lago-di-como", "sono Fulvio Verdolini e cerco un hotel a New York": MM + "new-york",
    "io e il mio compagno cerchiamo casa in affitto a Bari, non più di 500 euro": CASA + "affitto/residenziale/bari/?priceMax=500", "cerca una casa in vendita a Rimini sotto i 200mila euro": CASA + "vendita/residenziale/rimini/?priceMax=200000", "cerchiamo casa in affitto a Bari io e mia moglie": CASA + "affitto/residenziale/bari/",
    "allora senti mi devi trovare un appartamento in affitto a Lecce che costi al massimo 500 euro al mese": CASA + "affitto/residenziale/lecce/?priceMax=500", "quanto pago di affitto a Milano per un bilocale?": CASA + "affitto/residenziale/bilocali/milano/", "trova una casa in vendita a porto cesareo e scrivila nel file case": CASA + "vendita/residenziale/porto-cesareo/"}.items():
    trova(t)
    ver(pagine_dirette.serve(t) and CHIESTE == [giusto], f"«{t}»: parla come si parla, e la pagina si apre", CHIESTE)
r = righe("un hotel a Rimini per il ponte del 25 aprile")
ver(r and not any("€" in x for x in r), "per un ponte: gli alberghi, senza il prezzo dei giorni normali", r)
for che, enorme in (("righe vuote", "\n" * 1_500_000), ("«€» uno sotto l'altro", "€\n" * 750_000), ("numeri uno sotto l'altro", "1\n" * 750_000), ("alberghi", "Hotel Aurora\nVia Onda 1, Rimini, Italia\n7,7\n34 €\n" * 32_000)):
    PAGINE[MM + "rimini"], PAGINE[CASA + "affitto/residenziale/bilocali/bari/"], prima = enorme, enorme, time.process_time()
    trova(DI_RIMINI), trova(DI_BARI)
    ver(time.process_time() - prima < 1, f"due pagine da un milione e mezzo di caratteri, {che}: mezzo secondo l'una", time.process_time() - prima)
PAGINE[MM + "rimini"], PAGINE[CASA + "affitto/residenziale/bilocali/bari/"] = RIMINI, BARI

ver(TUTTE and all(re.fullmatch(r"https://www\.(?:momondo\.it/hotel/[a-z-]+|casa\.it/(?:affitto|vendita)/[a-z/-]+/(?:\?(?:(?:priceMin|priceMax)=\d+|sortType=price_asc|&)+)?)", u) for u in TUTTE), "in tutta la prova sono usciti solo indirizzi fatti cosi'", TUTTE)

# ---- «dopo domani», scritto staccato, e il prezzo che non e' di quella notte (31/12/2026)
for detto, cerca in (("trovami un hotel a Rimini dopo domani per due", "trovami un hotel a Rimini dopodomani per due"), ("un hotel a Rimini domani l'altro", "un hotel a Rimini dopodomani"), ("cheap hotel in Rimini the day after tomorrow", "cheap hotel in Rimini January 2")):
    pagine_dirette.DETTO.set(detto)
    r = una(cerca)
    ver("checkin=2027-01-02" in r["testo"] and "Hotel Salsedine" in r["elenco"], f"«{detto}»: la notte fra il 2 e il 3 gennaio", r)
pagine_dirette.DETTO.set("")
r = una("un hotel a Rimini sabato")
ver("se in quelle date hanno posto da qui non si vede" in r["testo"], "i prezzi e i posti di quella notte non li ha letti: si dice", r["testo"])
ver("hanno posto" not in una("un hotel a Rimini")["testo"], "senza date non se ne parla")

# ---- «la disponibilità si vede su Booking», e il link no: cinque risposte vere su dieci. Quello pronto l'AI l'aveva davanti, e lo mette l'app (31/12/2026)
from richiesta_intera import in_chat  # noqa: E402

LETTA = lambda d: "- {titolo}: {testo} ({url})\n    {elenco}".format(**una(d))  # noqa: E731
CON_DATE, SENZA_DATE = LETTA("un hotel a Rimini il 2 gennaio"), LETTA("un hotel a Rimini")
DUE = [x.partition("|")[0].strip() for x in una("un hotel a Rimini")["elenco"].split("\n")][:3]
PREZZI = [re.search(r"da ([\d.]+ €)", x)[1] for x in una("un hotel a Rimini")["elenco"].split("\n")][:3]
DETTA = "Ecco gli alberghi a Rimini per il 2 gennaio, coi prezzi «da»:\n" + "\n".join(f"- **{n}** – da {p} a notte" for n, p in zip(DUE, PREZZI))
r, volte = in_chat([], "trovami un hotel a Rimini il 2 gennaio", DETTA + "\n\nLa disponibilità si vede su Booking.", trovato=CON_DATE)
ver("[Camere libere e prezzi per le tue date, su Booking](https://www.booking.com/searchresults" in r["reply"] and "checkin=2027-01-02" in r["reply"] and DUE[0] in r["reply"], "il link con la citta' e le sue date c'e', sotto agli alberghi", r["reply"])
r, volte = in_chat([], "trovami un hotel a Rimini", DETTA.replace(" per il 2 gennaio", ""), trovato=SENZA_DATE)
ver("[Camere libere e prezzi su Booking, con la città già messa](https://www.booking.com/searchresults" in r["reply"] and "checkin" not in r["reply"], "senza date il link ha solo la citta'", r["reply"])
r, volte = in_chat([], "cheap hotel in Rimini on January 2", [("ricerca_web", {"query": "cheap hotel Rimini January 2"})], "Here are the cheapest hotels in Rimini for January 2:\n" + "\n".join(f"- **{n}** – from {p} per night" for n, p in zip(DUE, PREZZI)), trovato=CON_DATE)
ver("[Available rooms and prices for your dates, on Booking](" in r["reply"] and "Camere libere" not in r["reply"], "in inglese, la frase e' in inglese", r["reply"])
st = lambda testo, **k: {"messages": [{"role": "tool", "content": testo}], **k}  # noqa: E731
L = getattr(pagine_dirette, "col_link", lambda _s, x: x)
chiede = L(st(CON_DATE), DETTA + "\n\nVuoi che ne cerchi altri in centro?")
ver(chiede.endswith("Vuoi che ne cerchi altri in centro?") and "booking.com" in chiede, "la domanda in fondo resta l'ultima cosa", chiede)
bottoni = L(st(CON_DATE), DETTA + "\n\n```suggerimenti\n- Solo in centro\n```")
ver(bottoni.endswith("```") and bottoni.index("booking.com") < bottoni.index("```suggerimenti"), "e i pulsanti restano sotto", bottoni)
ver(L(st(CON_DATE), DETTA + "\n\nhttps://www.booking.com/searchresults.html?ss=Rimini") == DETTA + "\n\nhttps://www.booking.com/searchresults.html?ss=Rimini", "se c'e' gia' non si ripete")
ver(L(st(CON_DATE), "A Rimini il 2 gennaio piove.") == "A Rimini il 2 gennaio piove.", "se non parla di quegli alberghi, niente")
ver(L(st(CON_DATE, vocale=True), DETTA) == DETTA, "a voce un indirizzo non si legge")
ver(L(st(CON_DATE + "\n" + CON_DATE.replace("ss=Rimini", "ss=Riccione")), DETTA) == DETTA, "due citta': non se ne sceglie una")
ver(L({"messages": [{"role": "user", "content": CON_DATE}]}, DETTA) == DETTA, "conta solo quello che ha letto l'app")

# ---- dove si mangia: i motori danno TripAdvisor, TheFork e Yelp, che da qui non si leggono, e i nomi l'AI li inventava. PagineGialle si legge (31/12/2026)
from app import elenchi_letti, ricerca_profonda, search  # noqa: E402

PG = "https://www.paginegialle.it/ricerca/"
pagine_dirette.DETTO.set("")


def locali(che, citta, sigla, *voci):
    """Una pagina di PagineGialle, riga per riga come la legge il server: il nome (a volte in due righe), le recensioni, la categoria, la via col CAP, due parole, i servizi, il telefono."""
    righe = [f"{che} a {citta} - Pagine Gialle", "PagineGialle", "Profilo PagineGialle", "Recensioni", "Categorie più cercate", "Farmacie", "Ristoranti", "Vedi tutte", "Vedi su mappa", "Aperto ora", "Quartiere Murat", "Mostra di più", che, "a", "             ", f"            {citta}",
             "45", "risultati", "Rilevanza", "Distanza", "Popolarità", "Un assistente personale a tua disposizione!", "CHIAMA", "Per info su servizi e tariffe:"]
    for n, (nome, via, tel) in enumerate(voci):
        righe += [*nome.split("\n"), f"({30 - n})", "Ristoranti", f"{via} - 70126 {citta} ({sigla})", "Telefono", tel, "Prenota Tavolo"]
    return "\n".join([*righe, "Mostra altri risultati", "Ricerche correlate"])


SUSHI = [("Sushi\nMarea", "Via Salsedine, 145/147", "333 1234567"), ("Tokyo Aurora", "Via del Molo, 191", "080 5555555"), ("Onda Fusion Restaurant", "Via Fanale, 2/11", "0832 111111"), ("Cometa", "Viale Vela, 51", "0832 888888")]
PAGINE |= {PG + "ristorante%20sushi/Bari": locali("Ristorante sushi", "Bari", "BA", *SUSHI), PG + "ristorante/Lecce": locali("Ristorante", "Lecce", "LE", *((f"Trattoria Verdolini {n}", f"Via Verdi, {n}", "0832 999999") for n in range(1, 15))),
           PG + "ristorante%20greco/Lecce": locali("Ristorante greco", "Lecce", "LE", *SUSHI[:1])}
r = una("ristorante sushi a Bari")
ver(CHIESTE == [PG + "ristorante%20sushi/Bari"] and r["url"] == CHIESTE[0] and r["elenco"].split("\n    ")[:2] == ["Sushi Marea, Via Salsedine, 145/147, Bari (BA): tel. 333 1234567", "Tokyo Aurora, Via del Molo, 191, Bari (BA): tel. 080 5555555"], "sushi a Bari: nome, via e telefono", r)
ver("li' non ci sono" in r["testo"] and not re.search(r"\b(?:scrivi|dillo|di'|avvisa)\b", r["testo"]), "quello che la pagina non dice sta scritto come un fatto", r["testo"])
r = una("dove si mangia bene a Lecce?")
ver(CHIESTE == [PG + "ristorante/Lecce"] and r["elenco"].count(": tel.") == pagine_dirette.RIGHE and r["elenco"].endswith(elenchi_letti.CONTINUA), "di quattordici i primi dieci, e si dice che continua", r)
r = una("ristoranti a Lecce aperti stasera")
ver(r["elenco"].count(": tel.") == pagine_dirette.RIGHE and r["elenco"].endswith("(qui non c'e' scritto: gli orari. Non darlo per certo)"), "aperti stasera: gli orari li' non ci sono, e si dice", r)
ver(trova("ristorante greco a Lecce") == [] and CHIESTE == [PG + "ristorante%20greco/Lecce"], "un locale solo non e' un elenco: resta la ricerca")
for domanda, giusto in (("ristoranti di pesce a Otranto", "ristorante%20di%20pesce/Otranto"), ("pizzeria senza glutine a Bari", "pizzeria%20senza%20glutine/Bari"), ("mi consigli una trattoria a Matera?", "trattoria/Matera"), ("un'osteria tipica a Bologna", "osteria/Bologna"),
                        ("ristorante vegetariano a Firenze", "ristorante%20vegetariano/Firenze"), ("ristoranti a Reggio Calabria", "ristorante/Reggio%20Calabria"), ("ristoranti a San Vito lo Capo", "ristorante/San%20Vito%20lo%20Capo"), ("ristorante a Reggio nell'Emilia", "ristorante/Reggio%20Emilia"), ("ristoranti a La Spezia", "ristorante/La%20Spezia"), ("sushi Bari", "ristorante%20sushi/Bari"), ("best restaurants in Rome", "ristorante/Roma"),
                        ("pizzeria a Lecce con Fulvio stasera", "pizzeria/Lecce"), ("ristorante a Lecce per il funerale di Fulvio Verdolini", "ristorante/Lecce"), ("ristorante a Bari, mia moglie è incinta", "ristorante/Bari"), ("un ristorante a Lecce dove portare Ines", "ristorante/Lecce")):
    trova(domanda)
    ver(CHIESTE == [PG + giusto], f"«{domanda}»: nell'indirizzo il tipo di locale e il paese, e basta", CHIESTE)
for domanda in ("ristorante Verdolini a Lecce", "trattoria da Verdolini a Lecce", "telefono della trattoria Verdolini a Lecce", "ristoranti di pesce", "un ristorante in centro", "ristorante per la cena di Capodanno a Lecce", "cenone a Bari", "ristorante a Lecce per San Valentino",
                "ristoranti a Lecce o a Brindisi", "ristoranti nel Salento", "ristoranti tipici in Puglia", "ristorante a Londra", "ristorante da Paola a Lecce", "ricetta della pizza come in pizzeria a Napoli", "aprire un ristorante a Lecce", "scrivi una mail a un ristorante di Lecce", "lavorare in un ristorante a Lecce", "ristoranti" * 60):
    ver(trova(domanda) == [] and not CHIESTE, f"«{domanda[:60]}»: un locale preciso, un'altra cosa, o il paese non si sa: nessuna pagina", CHIESTE)
pagine_dirette.ACCESE = False
ver(trova("ristorante sushi a Bari") == [] and not CHIESTE, "spente con JACK_PAGINE_DIRETTE=0: niente")
pagine_dirette.ACCESE = True
ver(trova("ristorante sushi a Bari", ["verdolini.test"]) == [] and not CHIESTE, "ha scelto lui i siti da usare: gli altri no")
for guasto in (webpage.LetturaLinkError("chiuso"), "", "Pagina non trovata"):
    PAGINE[PG + "ristorante%20sushi/Bari"] = guasto
    ver(trova("ristorante sushi a Bari") == [], f"la pagina non si legge ({str(guasto)[:20]!r}): resta la ricerca")
PAGINE[PG + "ristorante%20sushi/Bari"] = locali("Ristorante sushi", "Bari", "BA", *SUSHI)

# i siti che da qui non si leggono vanno in fondo, che resti il posto agli altri
SITI = [{"titolo": n, "url": f"https://{n}/bari", "testo": ""} for n in ("www.tripadvisor.it", "www.thefork.it", "www.yelp.com", "guida.aurora.test", "blog.verdolini.test", "www.gamberorosso.it", "dove.cometa.test")]
scelti = [r["titolo"] for r in ricerca_profonda._scegli(SITI, "ristorante sushi a Bari", None)]
ver(scelti[:3] == ["guida.aurora.test", "blog.verdolini.test", "dove.cometa.test"], "prima chi si legge", scelti)
scelti = [r["titolo"] for r in ricerca_profonda._scegli(SITI, "che cosa vedere a Bari", None)]
ver(scelti[0] == "www.tripadvisor.it", "per le altre domande l'ordine e' quello di prima", scelti)

# tutto il giro: sopra i locali letti qui, sotto le altre pagine col loro elenco
PAGINE["https://guida.aurora.test/bari"] = "\n".join(["Dove mangiare il sushi a Bari", "di Mario Verdolini", *(x for n, v in (("Nebbia Sushi", "Via Scoglio, 1"), ("Vela Sushi", "Vicolo Salsedine, 39"), ("Faro Sushi", "P.zza Fanale 8/A")) for x in (n, "Il pesce crudo e' del giorno.", v))])
search.risultati_subito = lambda *_a, **_k: SITI[:4]
testo = asyncio.run(ricerca_profonda.subito("ristorante sushi a Bari"))
ver(testo.count(elenchi_letti.DILLO) == 1 and testo.index("Sushi Marea, Via Salsedine") < testo.index("guida.aurora.test") < testo.index("Nebbia Sushi, Via Scoglio, 1"), "all'AI arrivano i locali di PagineGialle, e quelli della guida", testo)
ver(all(re.fullmatch(r"https://(?:www\.paginegialle\.it/ricerca/[a-z%20]+/[A-Za-z%20]+|www\.(?:momondo|casa)\.it/.+|[a-z.]+\.(?:test|it|com)/bari)", u) for u in TUTTE), "in tutta la prova nessun nome in un indirizzo", TUTTE)

esci()
