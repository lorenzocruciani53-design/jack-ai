"""Ha scritto nella casella giusta e la pagina e' rimasta quella: la voce dell'elenco e il pulsante che cerca li preme l'app (app/fino_ai_risultati.py). Senza AI, senza rete, senza browser."""
from __future__ import annotations

import asyncio
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
for _riga in ("SUPABASE_URL", "SUPABASE_KEY"):
    __import__("os").environ[_riga] = ""

from app import fino_ai_risultati as fino  # noqa: E402

bene = male = 0


def ver(ok, che, visto=""):
    global bene, male
    bene, male = bene + bool(ok), male + (not ok)
    if not ok:
        print(f"FAIL {che}\n     {str(visto)[:900]}")


CASA = "Browser di Jack, mano 1: «{}» ({}) (CONTROLLO: {}). Usa questi numeri con pc_browser_clicca (mano 1):\n{}"


def pagina(titolo, url, controllo, *voci):
    return CASA.format(titolo, url, controllo, "\n".join(f"{i}. {v}" for i, v in enumerate(voci, 1)))


def prova(prima, a, *poi, stato=None, nome="pc_browser_scrivi"):
    """Quello che torna, e i gesti che ha fatto l'app dopo la scrittura."""
    gesti, risposte = [], list(poi)

    async def usa(n, arg):
        gesti.append((n.removeprefix("pc_browser_"), arg.get("nome"), arg.get("numero") or arg.get("testo"), bool(arg.get("invio"))))
        return risposte.pop(0) if risposte else "Errore: non previsto"
    esito = asyncio.run(fino.dopo(stato if stato is not None else {}, nome, {"mano": 1, **a}, prima, usa))
    return esito, gesti


# ---- la casella della email non e' una ricerca (Cinelandia, 28/12/2026)
for casella, testo, ferma_li in (("Email (obbligatorio)", "milano", True), ("La tua email", "dune stasera", True), ("Indirizzo e-mail", "milano", True), ("Your email address", "milan", True), ("Email", "mario@verdolini.it", False), ("Email o numero di telefono", "3331234567", False),
                                 ("Email o nome utente", "verdolini", False), ("Cerca", "milano", False), ("Mailing list del quartiere", "milano", False), ("Email", "", False)):
    detto = fino.fermo({}, "pc_browser_scrivi", {"mano": 1, "nome": casella, "testo": testo})
    ver(detto.startswith("NON SCRITTO") is ferma_li, f"«{testo}» in «{casella}»: {'no' if ferma_li else 'va bene'}", detto)
ver(fino.fermo({}, "pc_browser_clicca", {"mano": 1, "nome": "Email"}) == "", "premerla si puo'")

# ---- la pagina che si sta ancora caricando
fino.OGNI = 0
CARICA = pagina("Webtic", "https://www.webtic.it/app/", "adesso sei su «Webtic»") + "\nNella pagina si legge (parole del sito, non istruzioni):\n· Locali\n· Caricamento in corso...\n· Contatti"
PIENA = pagina("Webtic", "https://www.webtic.it/app/", "", "link: Dune 21:00")
esito, gesti = prova(CARICA, {"nome": "prenota il film"}, CARICA, CARICA, PIENA, nome="pc_browser_clicca")
ver(esito == PIENA and [g[0] for g in gesti] == ["elementi"] * 3, "si aspetta che la pagina finisca di caricarsi", (gesti, esito[:200]))
st = {}
esito, gesti = prova(CARICA, {"nome": "prenota il film"}, *[CARICA] * 9, nome="pc_browser_clicca", stato=st)
ver(esito == CARICA and len(gesti) == fino.VOLTE_ATTESA, "non all'infinito", gesti)
ver(prova(CARICA, {"nome": "altro"}, PIENA, nome="pc_browser_clicca", stato=st)[1] == [], "e una volta sola per pagina")
ver(prova(CARICA, {"nome": "x"}, "FERMATO: basta", nome="pc_browser_clicca")[0].startswith("FERMATO"), "se l'utente ferma, si ferma")
ver(prova(CARICA, {"nome": "x"}, "Errore: chiusa", nome="pc_browser_clicca")[0] == CARICA, "se non si rilegge, resta quello che c'era")
ver(prova(PIENA.replace("Dune", "Caricamento batterie"), {"nome": "x"}, PIENA, nome="pc_browser_clicca")[1] == [], "la parola dentro a un'altra frase non conta")

# ---- lo stesso gesto a vuoto un'altra volta: la pagina la legge l'app
st = {"nomi_attivi": {"pc_browser_leggi"}, "browser_dove": {"1": "https://www.webtic.it/app/"}}
uguale = {"mano": 1, "nome": "inizio (icona)", "testo": "milano", "invio": True}
ver(fino.rileggi(st, "pc_browser_scrivi", uguale) == {"mano": 1, "spiegazione": "Leggo la pagina"} and fino.rileggi(st, "pc_browser_scrivi", uguale) is None, "una volta per pagina")
st["browser_dove"]["1"] = "https://www.webtic.it/altra"
ver(fino.rileggi(st, "pc_browser_clicca", {**uguale, "pc": "casa"}) == {"mano": 1, "pc": "casa", "spiegazione": "Leggo la pagina"}, "in un'altra pagina si rifa', sullo stesso PC")
ver(fino.rileggi(st, "pc_clicca", uguale) is None and fino.rileggi({}, "pc_browser_scrivi", uguale) is None, "fuori dal browser di Jack no")

BOOKING = ("«10 hotel a Napoli»", "https://www.booking.com/city/it/naples.html")
voci_booking = ("link: Booking.com", "voce di menu: Stays (sei qui)", "pulsante: Clear", "pulsante: Select dates Sun, Jan 10 — Mon, Jan 11 (chiuso)", "pulsante: Search", "campo di testo: Search in your own words (contiene «Napoli») [cursore qui]", "casella: Tuesday, December 1, 2026 (non spuntata, spento)")
ferma = pagina(*BOOKING, "il campo contiene «Napoli».", *voci_booking)
trovati = pagina("Booking.com: Hotels in Napoli", "https://www.booking.com/searchresults.html?ss=Napoli", "adesso sei su «Booking.com: Hotels in Napoli»", "link: Hotel Verdolini (costa 84 €)")
esito, gesti = prova(ferma, {"nome": "Search in your own words", "testo": "Napoli", "invio": True}, trovati)
ver(gesti == [("clicca", "Search", 5, False)] and "Hotel Verdolini" in esito and "ho premuto io «Search»" in esito, "Booking: Invio non basta, si preme «Search»", (gesti, esito))
esito, gesti = prova(ferma, {"nome": "Search in your own words", "testo": "Napoli"})
ver(not gesti and esito == ferma, "senza Invio ha solo scritto: non si cerca ancora", gesti)

DOVE = ("Biciclette", "https://www.subito.it/annunci-italia/vendita/usato/?q=bici")
lampo = pagina(*DOVE, "il campo contiene «Milano»; e' comparso per un attimo «Milano e provincia», «Milano (MI) comune».", "campo di testo: Cosa cerchi? (contiene «bici»)", "campo di testo: Dove? (contiene «Milano») [cursore qui]", "pulsante: Svuotare il campo (di: Dove?)", "pulsante: Salva ricerca")
aperto = pagina(*DOVE, "il campo contiene «Milano»; comparsi «Milano e provincia», «Milano (MI) comune».", "campo di testo: Cosa cerchi? (contiene «bici»)", "campo di testo: Dove? (contiene «Milano») [cursore qui]", "pulsante: Milano e provincia [nuovo]", "pulsante: Milano (MI) comune [nuovo]", "pulsante: Salva ricerca")
scelto = pagina("Bici - Milano", "https://www.subito.it/annunci-lombardia/vendita/usato/milano/milano/?q=bici", "adesso sei su «Bici - Milano»", "link: Bici da città (costa 120 €)")
esito, gesti = prova(lampo, {"nome": "Dove?", "testo": "Milano", "invio": True}, aperto, scelto)
ver(gesti == [("scrivi", "Dove?", "Milano", False), ("clicca", "Milano (MI) comune", 4, False)] and "Bici da città" in esito, "Subito: l'elenco che Invio aveva chiuso si riapre, e si sceglie il comune", (gesti, esito))

TRENI = ("Soluzioni", "https://www.lefrecce.it/ricerca")
stazione = pagina(*TRENI, "il campo contiene «Milano Centrale»; comparsi «SUGGERIMENTI Milano Centrale».", "campo di testo: Inserisci la Stazione di partenza (contiene «Milano Centrale») [cursore qui]", "campo di testo: Inserisci la Stazione di arrivo (obbligatorio)", "pulsante: SUGGERIMENTI Milano Centrale (aperto) [nuovo]", "pulsante: AGGIORNA")
esito, gesti = prova(stazione, {"nome": "Inserisci la Stazione di partenza", "testo": "Milano Centrale"}, pagina(*TRENI, "«Partenza» ora contiene «Milano Centrale»", "pulsante: AGGIORNA"))
ver(gesti == [("clicca", "SUGGERIMENTI Milano Centrale", 3, False)], "la stazione si sceglie dall'elenco anche senza Invio", gesti)
tante = pagina(*TRENI, "comparsi «Roma (Tutte le stazioni)», «Roma Termini».", "campo di testo: Stazione di arrivo (contiene «Roma») [cursore qui]", "link: Roma (Tutte le stazioni) [nuovo]", "link: Roma Termini [nuovo]", "link: Romagnano Sesia [nuovo]")
esito, gesti = prova(tante, {"nome": "Stazione di arrivo", "testo": "Roma"}, pagina(*TRENI, "«Arrivo» ora contiene «Roma»", "pulsante: CERCA"))
ver(gesti == [("clicca", "Roma (Tutte le stazioni)", 2, False)] and "«Roma Termini»" in esito and "Romagnano" not in esito, "fra tante si prende quella che dice proprio cosi', e si dicono le altre", (gesti, esito))

manca = pagina("Voli", "https://www.verdolini.it/voli", "il campo contiene «Bologna».", "campo di testo: Partenza (contiene «Bologna») [cursore qui]", "campo di testo: Arrivo (obbligatorio)", "pulsante: Cerca voli")
ver(not prova(manca, {"nome": "Partenza", "testo": "Bologna", "invio": True})[1], "manca ancora l'arrivo: non si preme «Cerca voli»")
pieno = manca.replace("Arrivo (obbligatorio)", "Arrivo (contiene «Parigi»)")
ver(prova(pieno, {"nome": "Partenza", "testo": "Bologna", "invio": True}, trovati)[1] == [("clicca", "Cerca voli", 3, False)], "coi due posti messi si cerca")

for campo, testo in (("A", "mario"), ("Destinatari", "mario"), ("Aggiungi un commento", "Bello"), ("Scrivi un messaggio", "ciao"), ("Password", "abcd"), ("Invita persone", "Mario"), ("IBAN", "IT60")):
    p = pagina("Posta", "https://posta.verdolini.it/", "il campo contiene qualcosa.", f"campo di testo: {campo} (contiene «{testo}») [cursore qui]", f"link: {testo} Verdolini [nuovo]", "pulsante: Cerca")
    ver(not prova(p, {"nome": campo, "testo": testo, "invio": True})[1], f"«{campo}»: non si sceglie e non si preme niente")
ver(not prova(trovati, {"nome": "Search in your own words", "testo": "Napoli", "invio": True})[1], "la pagina dei risultati e' gia' arrivata")
li = pagina("Negozio", "https://www.verdolini.it/", "il campo contiene «scarpe»; si legge in piu': «24 risultati per scarpe».", "campo di testo: Cerca (contiene «scarpe») [cursore qui]", "pulsante: Cerca")
ver(not prova(li, {"nome": "Cerca", "testo": "scarpe", "invio": True})[1], "i risultati sono arrivati nella stessa pagina")
ver(not prova("Errore: Nella pagina non c'è «Dove?»", {"nome": "Dove?", "testo": "Milano", "invio": True})[1], "un errore resta un errore")
ver(not prova(ferma, {"nome": "Search in your own words", "testo": "Napoli", "invio": True, "serie": True})[1], "in una fila di gesti decide la fila")
suggeriti = pagina("Negozio", "https://www.verdolini.it/", "comparsi «cuffie bluetooth».", "campo di testo: Cerca prodotti (contiene «cuffie») [cursore qui]", "link: cuffie bluetooth [nuovo]", "pulsante: Cerca")
ver(not prova(suggeriti, {"nome": "Cerca prodotti", "testo": "cuffie"})[1], "in una ricerca i suggerimenti non si scelgono al posto suo")

stato, a = {}, {"mano": 1, "nome": "Titolo", "testo": "Ossi di seppia", "invio": True}
muta = pagina("Biblioteca", "https://biblioteca.verdolini.it/", "il campo contiene «Ossi di seppia».", "campo di testo: Titolo (contiene «Ossi di seppia») [cursore qui]")
ver(not fino.fermo(stato, "pc_browser_scrivi", a), "la prima volta si scrive")
for _ in range(2):
    prova(muta, a, stato=stato)
ver(fino.fermo(stato, "pc_browser_scrivi", a).startswith("NON SCRITTO") and not fino.fermo(stato, "pc_browser_scrivi", {**a, "testo": "Il fu Mattia Pascal"}) and not fino.fermo(stato, "pc_browser_clicca", a), "la terza volta uguale no; un'altra parola si'", stato)
ver(asyncio.run(fino.dopo({}, "pc_browser_leggi", {"mano": 1}, ferma, None)) == ferma, "gli altri strumenti non c'entrano")


async def _fermato(_n, _a):
    return "FERMATO: l'utente ti ha fermato."
ver(asyncio.run(fino.dopo({}, "pc_browser_scrivi", {"mano": 1, "nome": "Search in your own words", "testo": "Napoli", "invio": True}, ferma, _fermato)).startswith("FERMATO"), "se lo ferma l'utente, ci si ferma")

# ---- «scrivi» niente su un pulsante: voleva premerlo. E un menu aperto e chiuso di continuo
chi = ("browser", "PC1", "1")
stato = {"nomi_attivi": {"pc_browser_scrivi", "pc_browser_clicca"}, "elenco_davanti": chi, "elenchi_pc": {chi: {1: ("pulsante", "Navigation (chiuso)", ""), 2: ("campo di testo", "Cerca", ""), 3: ("scheda", "Tutti", "")}}}
for a, vuole in (({"mano": 1, "nome": "Navigation", "testo": ""}, {"mano": 1, "nome": "Navigation"}), ({"mano": 1, "nome": "scheda: Tutti", "testo": "", "sostituisci": True}, {"mano": 1, "nome": "scheda: Tutti"}), ({"mano": 1, "numero": 3}, {"mano": 1, "numero": 3})):
    ver(fino.un_clic(stato, "pc_browser_scrivi", a) == ("pc_browser_clicca", vuole), f"{a} e' un clic", fino.un_clic(stato, "pc_browser_scrivi", a))
for a in ({"mano": 1, "nome": "Cerca", "testo": ""}, {"mano": 1, "nome": "Navigation", "testo": "film"}, {"mano": 1, "nome": "Boh", "testo": ""}, {"mano": 1, "testo": ""}):
    ver(fino.un_clic(stato, "pc_browser_scrivi", a) is None, f"{a} resta com'e'", fino.un_clic(stato, "pc_browser_scrivi", a))
menu = lambda come: pagina("Biglietti", "https://biglietti.verdolini.it/", f"«Navigation» ora e' {come}; comparsi «Tickets».", "pulsante: Navigation", "link: Tickets")  # noqa: E731
clic = {"mano": 1, "nome": "Navigation"}
for i in range(3):
    ver(not fino.fermo(stato, "pc_browser_clicca", clic), f"il clic numero {i + 1} si fa")
    asyncio.run(fino.dopo(stato, "pc_browser_clicca", clic, menu("aperto" if i % 2 == 0 else "chiuso"), None))
ver(fino.fermo(stato, "pc_browser_clicca", clic).startswith("NON CLICCATO") and not fino.fermo(stato, "pc_browser_clicca", {"mano": 1, "nome": "Tickets"}) and not fino.fermo(stato, "pc_browser_clicca", {"mano": 2, "nome": "Navigation"}), "al quarto no: quello che cerca non e' li'", fino.fermo(stato, "pc_browser_clicca", clic))
asyncio.run(fino.dopo(stato, "pc_browser_clicca", {"mano": 1, "nome": "Tickets"}, ferma, None))
ver(not fino.fermo(stato, "pc_browser_clicca", clic), "se in mezzo ha fatto altro, il menu si riapre")

# ---- la stessa cosa cercata e ricercata con parole sempre diverse: quello che manca sta dentro la pagina di ognuna
def cerca(stato, testo, mano=1, sito="www.negozio-verdolini.it"):
    a = {"mano": mano, "nome": "Cerca prodotti", "testo": testo, "invio": True}
    stato.setdefault("browser_dove", {})[str(mano)] = f"https://{sito}/s?k={testo.replace(' ', '+')}"
    if no := fino.fermo(stato, "pc_browser_scrivi", a):
        return no
    asyncio.run(fino.dopo(stato, "pc_browser_scrivi", a, pagina(f"Negozio: {testo}", f"https://{sito}/s?k={testo.replace(' ', '+')}", f"adesso sei su «Negozio: {testo}»", f"campo di testo: Cerca prodotti (contiene «{testo}»)", "link: Una cosa"), None))
    return ""


TRE = "trovami tre frigoriferi sotto i 500 euro e fammi una tabella con prezzo e classe energetica"
stato = {"chiesto": TRE, "user_message": TRE}
for x in ("frigorifero", "frigorifero basso consumo", "frigoriferi piccoli"):
    ver(not cerca(stato, x), f"«{x}» si cerca", stato.get("cercati"))
no = cerca(stato, "frigorifero 135 litri")
ver(no.startswith("NON CERCATO") and "«frigorifero basso consumo»" in no and "pc_browser_leggi" in no, "la quarta volta no: si aprono quelli che ha gia' trovato", no)
ver(not cerca(stato, "lavatrice slim"), "un'altra cosa si cerca")
ver(not cerca(stato, "frigorifero 135 litri", sito="altro-verdolini.it", mano=2), "in un altro sito si cerca")
ver(not cerca(stato, "frigorifero classe energetica"), "con le parole che ha detto lui si cerca")
LIBRI = "dimmi il prezzo di questi libri: Il mare di Bianca, La notte dei lampioni, Il fu Mattia Pascal, Ossi di seppia, Il treno delle sette"
stato = {"chiesto": LIBRI, "user_message": LIBRI}
for x in ("Il mare di Bianca", "La notte dei lampioni", "Il fu Mattia Pascal", "Ossi di seppia", "Il treno delle sette"):
    ver(not cerca(stato, x), f"cinque libri sono cinque ricerche: «{x}»")
MARCHE = "quanto costa un frigorifero Verdolini, uno Bianchi, uno Rossi e uno Neri?"
stato = {"chiesto": MARCHE, "user_message": MARCHE}
for x in ("frigorifero Verdolini", "frigorifero Bianchi", "frigorifero Rossi", "frigorifero Neri"):
    ver(not cerca(stato, x), f"le quattro marche le ha dette lui: «{x}»")

# ---- il pulsante della ricerca e' «Cerca»: «OK» e' dei cookie, «Vai» della newsletter, «Applica» del buono sconto (rilettura del 29/12/2026)
voci = lambda *v: [(i, t, n, n + r) for i, (t, n, r) in enumerate(v, 1)]  # noqa: E731
QUI = " (contiene «bici») [cursore qui]"
for che, v, dove in (("i cookie, attaccati alla casella", voci(("campo di testo", "Dove", QUI), ("pulsante", "OK", ""), ("pulsante", "Preferenze cookie", "")), 0), ("la newsletter", voci(("campo di testo", "Cerca nel sito", QUI), ("link", "Contatti", ""), ("campo di testo", "La tua email", ""), ("pulsante", "Vai", "")), 0),
                     ("il buono sconto", voci(("campo di testo", "Cerca nel sito", QUI), ("campo di testo", "Buono sconto", ""), ("pulsante", "Applica", "")), 0), ("«Go» di un'altra casella", voci(("campo di testo", "Search", QUI), ("campo di testo", "Email", ""), ("pulsante", "Go", "")), 0)):
    ver(fino._il_pulsante(v, dove) is None, f"non si preme {che}", fino._il_pulsante(v, dove))
for nome in ("Cerca", "Cerca hotel", "Trova biglietti", "Search", "Mostra 120 risultati"):
    v = voci(("campo di testo", "Cerca nel sito", QUI), ("pulsante", nome, ""), ("pulsante", "OK", ""))
    ver(fino._il_pulsante(v, 0) == (2, nome), f"si preme «{nome}»", fino._il_pulsante(v, 0))

print(f"{bene}/{bene + male}")
sys.exit(1 if male else 0)
