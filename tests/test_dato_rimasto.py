"""Prima di «Salva»: quello che ha detto l'utente e' finito tutto nella finestra? (app/dato_rimasto.py). E «apri Corsa», quando Corsa e' un link della pagina. Niente AI e niente PC."""
import asyncio
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import dato_rimasto as D, elenco_visto as V, passi_pc, ragionamento  # noqa: E402

esiti = []


def ver(c, n, extra=""):
    esiti.append(bool(c))
    print("OK  " if c else "FAIL", n, "" if c else f"  -> {extra!r}"[:900])


# --- i dati detti dall'utente
CLIENTE = ("Nel gestionale che ho aperto inserisci un cliente nuovo: Mario Verdolini, Via del Lago 12, Sabaudia, telefono 0773 555 0199, cliente dal 3 novembre 2026, è un'azienda, "
           "iscrivilo alla newsletter, e salva.")
TAVOLO = "Vai su trattoria-verdolini.test e prenota un tavolo per 4 persone per il 9 gennaio alle 20:30, a nome Mario Verdolini, telefono 0773 555 0199."
for chiesto, attesi in (
        (CLIENTE, ["Mario Verdolini", "Via del Lago 12", "Sabaudia", "0773 555 0199"]),
        (TAVOLO, ["20:30", "Mario Verdolini", "0773 555 0199"]),
        ("Nel programma del magazzino registra un carico: articolo FLT-2040, quantità 36, scaffale B7.", ["FLT-2040", "B7"]),
        ("Apri il blocco note, scrivi la lista della spesa: latte, pane, uova e caffè, una cosa per riga, e salvala sul desktop col nome spesa.", []),
        ("Trova le scarpe da corsa più economiche disponibili nel 43 e mettile nel carrello.", []),
        ("Registra Anna De Santis e Luca D'Amico, mail anna@verdolini.test", ["Anna De Santis", "Luca D'Amico", "anna@verdolini.test"]),
        ("Register Anna Rossi, customer since 3 November 2026, phone 555 0199", ["Anna Rossi", "555 0199"]),
        ("", []), (None, [])):
    ver(D.dati(chiesto) == attesi, f"i dati di: {str(chiesto)[:60]}", D.dati(chiesto))
ver(D.dati("Il foglio con le letture è nei Documenti, mettile nel programma") == [] and D.dati("La lista sta sul Desktop, cliente Marta Verdolini") == ["Marta Verdolini"], "la cartella dove sta il foglio non e' un dato da scrivere", D.dati("Il foglio è nei Documenti"))

# --- la scheda del gestionale, com'era quel giorno
SCHEDA = ("Cliccato «Nuovo cliente».\n\nAdesso, finestra «Nuovo cliente» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Nome [cursore qui]\n2. campo di testo: Cognome\n"
          "3. campo di testo: Indirizzo\n4. menu a tendina: Città\n5. pulsante: Open\n6. campo di testo: Telefono\n7. campo di testo: Cliente dal (una data) (contiene «24/12/2026»)\n"
          "8. scelta: Privato (scelta)\n9. scelta: Azienda (non scelta)\n10. casella: Iscritto alla newsletter (non spuntata)\n11. pulsante: Salva\n12. pulsante: Annulla")


def davanti(testo=SCHEDA, azione="schermo_clicca_elemento", a=None, **stato):
    s = {"pc_id": "PC1", **stato}
    V.segna(s, "PC1", azione, a or {}, {"ok": True, "testo": testo})
    return s


def scrive(s, campo, testo, strumento="pc_scrivi_testo", **a):
    D.segna(s, strumento, {"nome": campo, "testo": testo, **a}, "Scritto.")


def tutto_meno(*lascia):
    s = davanti()
    for campo, testo in (("Nome", "Mario"), ("Cognome", "Verdolini"), ("Indirizzo", "Via del Lago 12"), ("Città", "Sabaudia"), ("Telefono", "0773 555 0199"), ("Cliente dal", "03/11/2026")):
        if campo not in lascia:
            scrive(s, campo, testo)
    for voce in ("Azienda", "Iscritto alla newsletter"):
        if voce not in lascia:
            D.segna(s, "pc_clicca_elemento", {"nome": voce}, "Cliccato.")
    return s


SALVA = ("pc_clicca_elemento", {"nome": "Salva"}, CLIENTE)
s = tutto_meno("Città")
t = D.fermo(s, *SALVA)
ver(t.startswith("NON PREMUTO: prima controlla.") and "vuoti: «Città»" in t and "da nessuna parte: «Sabaudia»" in t and "spuntate" not in t, "«Città» vuota e «Sabaudia» mai scritta: «Salva» non parte", t)
ver(D.fermo(s, *SALVA) == "", "se lo ripreme parte: puo' aver ragione lei")
ver(D.fermo(tutto_meno(), *SALVA) == "", "scritto tutto: si salva senza fermarsi", D.fermo(tutto_meno(), *SALVA))
t = D.fermo(tutto_meno("Azienda", "Iscritto alla newsletter"), *SALVA)
ver("ne ha parlato: «Azienda», «Iscritto alla newsletter»" in t and "vuoti" not in t, "«è un'azienda», «iscrivilo alla newsletter»: la scelta e la casella", t)
t = D.fermo(tutto_meno("Telefono", "Città"), *SALVA)
ver("«Città», «Telefono»" in t and "«Sabaudia», «0773 555 0199»" in t, "due campi rimasti indietro, tutti e due insieme", t)
s = davanti(SCHEDA.replace("Nome [cursore", "Nome (contiene «Mario») [cursore").replace("Cognome", "Cognome (contiene «Verdolini»)").replace("Indirizzo", "Indirizzo (contiene «Via del Lago, 12»)").replace("Città", "Città (contiene «Sabaudia»)")
            .replace("Telefono", "Telefono (contiene «07735550199»)").replace("Azienda (non scelta)", "Azienda (scelta)").replace("newsletter (non spuntata)", "newsletter (spuntata)").replace("24/12/2026", "03/11/2026"))
ver(D.fermo(s, *SALVA) == "", "compilata da qualcun altro, o riletta: vale quello che c'e' scritto", D.fermo(s, *SALVA))
s = tutto_meno("Città")
D.segna(s, "pc_clicca_elemento", {"nome": "voce di elenco: Sabaudia"}, "Cliccato.")
ver(D.fermo(s, *SALVA) == "", "scelta cliccando la voce della tendina: c'e'", D.fermo(s, *SALVA))
# --- le date: il campo ha gia' quella di oggi, e il programma non si lamenta
t = D.fermo(tutto_meno("Cliente dal"), *SALVA)
ver("In «Cliente dal» c'e' ancora «24/12/2026»" in t and "«3 novembre 2026»" in t and "vuoti" not in t, "«cliente dal 3 novembre», e nel campo c'e' ancora oggi", t)
for come in ("03/11/2026", "3 novembre 2026", "2026-11-03", "3/11/26", "11/03/2026"):
    s = tutto_meno("Cliente dal")
    scrive(s, "Cliente dal", come)
    ver(D.fermo(s, *SALVA) == "", f"la stessa data scritta {come}", D.fermo(s, *SALVA))
s = tutto_meno("Cliente dal")
scrive(s, "Cliente dal", "24/12/2026")
ver("«3 novembre 2026»" in D.fermo(s, *SALVA) or D.fermo(s, *SALVA) == "", "ha scritto la data sbagliata: il campo l'ha toccato lei")
t = D.fermo(tutto_meno("Cliente dal", "Indirizzo", "Città"), *SALVA)
ver(all(x in t for x in ("«Indirizzo», «Città»", "c'e' ancora «24/12/2026»", "«Via del Lago 12», «Sabaudia», «3 novembre 2026»")), "il cliente del terzo giro: indirizzo, citta' e data, tutto in un avviso solo", t)
ver(D._date("per 4 persone il 9 gennaio alle 20:30, 12 bottiglie, art. 36") == ["9 gennaio"], "«4 persone» non e' una data", D._date("per 4 persone il 9 gennaio alle 20:30, 12 bottiglie, art. 36"))
s = tutto_meno("Città")
scrive(s, "Città", "Sabaudia")
s2 = tutto_meno("Città")
D.segna(s2, "pc_scrivi_testo", {"nome": "Città", "testo": "Sabaudia"}, "Errore: non ho potuto scrivere")
ver(D.fermo(s, *SALVA) == "" and D.fermo(s2, *SALVA) != "", "un gesto andato male non conta")

# --- i siti
MODULO = ("Browser di Jack, mano 1: «Trattoria Verdolini - Prenota» (https://trattoria-verdolini.test/prenota). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Home\n"
          "2. campo di testo: Cerca nel sito\n3. campo di testo: Nome e cognome (obbligatorio)\n4. campo di testo: Telefono (obbligatorio)\n5. menu a tendina: Persone (si sceglie tra: 1, 2, 3, 4)\n"
          "6. campo di testo: Giorno (una data)\n7. menu a tendina: Ora (si sceglie tra: 19:30, 20:00, 20:30)\n8. area di testo: Note\n9. casella: Ho letto l'informativa sulla privacy (non spuntata)\n10. pulsante: Prenota")


def modulo(*pieni, chiesto=TAVOLO):
    s = davanti(MODULO, "browser_apri", {"mano": 1})
    for campo, testo in pieni:
        scrive(s, campo, testo, "pc_browser_scrivi", mano=1)
    return D.fermo(s, "pc_browser_clicca", {"mano": 1, "nome": "Prenota"}, chiesto)


TUTTI = (("Nome e cognome", "Mario Verdolini"), ("Telefono", "0773 555 0199"), ("Persone", "4"), ("Giorno", "09/01/2027"), ("Ora", "20:30"))
ver(modulo(*TUTTI) == "", "le note vuote e l'informativa: non ne ha parlato, si prenota", modulo(*TUTTI))
t = modulo(*TUTTI, chiesto=TAVOLO + " Nelle note scrivi che è un compleanno.")
ver("vuoti: «Note»" in t, "se delle note ha parlato, sono da scrivere", t)
t = modulo(*TUTTI[:3], TUTTI[4])
ver("«Giorno»" in t and "«9 gennaio»" in t, "il giorno rimasto indietro", t)
t = modulo(*TUTTI[:2], *TUTTI[3:4])
ver("«Persone»" in t and "20:30" in t and "«Ora»" in t, "persone e ora rimaste indietro", t)
ver(modulo(*TUTTI, chiesto=TAVOLO + " Non serve scrivere niente nelle note.") == "", "se ha detto che non serve, no")
ver("Cerca nel sito" not in modulo(*TUTTI[1:]) and "Nome e cognome" in modulo(*TUTTI[1:]), "la casella di ricerca non e' un campo del modulo", modulo(*TUTTI[1:]))

# --- dove non c'entra
for testo, bottone, chiesto, perche in (
        ("Finestra «Salva con nome»:\n1. campo di testo: Nome file:\n2. campo di testo: Cerca in Desktop\n3. pulsante: Salva", "Salva", "Scrivi una lettera a Mario Verdolini e salvala sul desktop", "«Salva con nome» non e' un modulo"),
        (SCHEDA, "Annulla", CLIENTE, "«Annulla» si puo' sempre premere"),
        (SCHEDA, "Salva", "Premi Salva", "non ha dato nessun dato"),
        ("Finestra «Verdolini»:\n1. campo di testo: Scrivi un messaggio (contiene «Arrivo alle 20:30»)\n2. campo di testo: Cerca o avvia una nuova chat\n3. pulsante: Invia", "Invia", "Scrivi a Mario Verdolini che arrivo alle 20:30", "un messaggio gia' scritto"),
        ("Browser di Jack, mano 1: «Nike Pegasus» (https://scarpe.test/p). Per cliccare:\n1. campo di testo: La tua email\n2. pulsante: Aggiungi al carrello", "Aggiungi al carrello", "Metti le Nike Pegasus nel carrello", "un negozio"),
        ("Finestra «Domanda»:\n1. pulsante: Salva\n2. pulsante: Non salvare", "Salva", CLIENTE, "una domanda senza campi")):
    s = davanti(testo)
    ver(D.fermo(s, "pc_clicca_elemento", {"nome": bottone}, chiesto) == "", f"non c'entra: {perche}", D.fermo(davanti(testo), "pc_clicca_elemento", {"nome": bottone}, chiesto))
ver(D.fermo({"pc_id": "PC1"}, *SALVA) == "" and D.fermo(davanti(), "pc_scrivi_testo", {"nome": "Nome", "testo": "x"}, CLIENTE) == "" and D.fermo(davanti(), "pc_clicca_elemento", {"nome": "Salva"}, None) == "", "senza un elenco davanti, o senza parole dell'utente, niente")

# --- dentro una fila di gesti: si ferma li', dice che cosa manca, e la seconda volta parte
fatti = []


async def uno(st, nome, a):
    if no := D.fermo(st, nome, a, CLIENTE):
        return no
    fatti.append((nome, a.get("nome")))
    D.segna(st, nome, a, "Fatto.")
    return "Fatto. (CONTROLLO: ok.)"


s = {**davanti(), "quaderno": ragionamento.Quaderno(CLIENTE), "messages": [], "chiesto": CLIENTE, "user_message": CLIENTE}
prima = [{"fai": "scrivi", "nome": "Nome", "testo": "Mario"}, {"fai": "scrivi", "nome": "Cognome", "testo": "Verdolini"}, {"fai": "scrivi", "nome": "Indirizzo", "testo": "Via del Lago 12"},
         {"fai": "scrivi", "nome": "Telefono", "testo": "0773 555 0199"}, {"fai": "clicca", "nome": "Azienda"}, {"fai": "clicca", "nome": "Iscritto alla newsletter"}, {"fai": "clicca", "nome": "Salva"}]
t = asyncio.run(passi_pc.esegui(s, {"dove": "schermo", "passi": prima}, uno))
ver(t.startswith("FERMO AL GESTO 7 DI 7") and "«Città»" in t and "«Sabaudia»" in t and ("pc_clicca_elemento", "Salva") not in fatti, "nella fila si ferma prima di «Salva»", t)
fatti.clear()
t = asyncio.run(passi_pc.esegui(s, {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Città", "testo": "Sabaudia"}, {"fai": "clicca", "nome": "Salva"}]}, uno))
ver(t.startswith("FATTI 2 GESTI SU 2") and fatti == [("pc_scrivi_testo", "Città"), ("pc_clicca_elemento", "Salva")], "scritta la citta', lo stesso «Salva» parte", (t, fatti))
s = {**davanti(), "quaderno": ragionamento.Quaderno(CLIENTE), "messages": [], "chiesto": CLIENTE, "user_message": CLIENTE}
fatti.clear()
asyncio.run(passi_pc.esegui(s, {"dove": "schermo", "passi": prima}, uno))
t = asyncio.run(passi_pc.esegui(s, {"dove": "schermo", "passi": prima[-2:]}, uno))
ver(t.startswith("FATTI 2") and fatti[-1] == ("pc_clicca_elemento", "Salva"), "se lo ripreme com'era, parte (non e' «gia' fallito»)", (t, fatti))

# --- «apri Corsa», e Corsa e' un link della pagina davanti
NEGOZIO = "Browser di Jack, mano 1: «Scarpe Verdolini» (https://scarpe-verdolini.test/). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Corsa\n2. link: Tempo libero\n3. link: Carrello (0)\n4. pulsante: Cerca"
s = davanti(NEGOZIO, "browser_apri", {"mano": 1})
for detto in ({"cosa": "Corsa"}, {"url": "corsa"}, {"url": "https://scarpe-verdolini.test/Corsa"}, {"url": "https://www.scarpe-verdolini.test/corsa/"}, {"url": "scarpe-verdolini.test/corsa.html"}):
    r = V.intendi(s, "pc_browser_apri", {**detto, "spiegazione": "x", "pc": "PC1"})
    ver(r[0] == "pc_browser_clicca" and r[1]["numero"] == 1 and r[1]["nome"] == "Corsa" and r[1]["mano"] == 1 and "url" not in r[1], f"apri {next(iter(detto.values()))}: e' il link che ha davanti", r)
ver(V.intendi(s, "pc_browser_apri", {"url": "https://scarpe-verdolini.test/tempo-libero"})[1].get("nome") == "Tempo libero", "coi trattini al posto degli spazi")
for detto in ({"url": "https://altro-sito.test/Corsa"}, {"url": "https://scarpe-verdolini.test/"}, {"url": "https://scarpe-verdolini.test/uomo/corsa"}, {"url": "scarpe-verdolini.test"}, {"cosa": "scarpe da corsa economiche"},
              {"cosa": "Cerca"}, {"url": "https://scarpe-verdolini.test/prodotto-7"}, {"cosa": ""}, {"url": "https://scarpe-verdolini.test/corsa?pagina=2"}, {"cosa": "Corsa", "mano": 2}):
    ver(V.intendi(s, "pc_browser_apri", detto) == ("pc_browser_apri", detto), f"resta com'era: {detto}", V.intendi(s, "pc_browser_apri", detto))
ver(V.intendi({}, "pc_browser_apri", {"cosa": "Corsa"}) == ("pc_browser_apri", {"cosa": "Corsa"}), "senza una pagina davanti cerca su internet, come prima")
s["letti_pc"] = ["Browser di Jack, mano 1: «Scarpe Verdolini» (https://scarpe-verdolini.test/)\n(E' la pagina che l'utente ha davanti adesso. Quella dove lavoravi prima, «Corsa», https://scarpe-verdolini.test/corsa/ e' rimasta aperta: se parlava di quella…)"]
for detto in ({"url": "https://scarpe-verdolini.test/corsa/"}, {"url": "https://scarpe-verdolini.test/corsa"}, {"url": "scarpe-verdolini.test/corsa"}):
    ver(V.intendi(s, "pc_browser_apri", detto) == ("pc_browser_apri", detto), f"la scheda di prima, detta dal PC col suo indirizzo: ci torna, e non clicca in quella dell'utente ({detto['url']})", V.intendi(s, "pc_browser_apri", detto))
ver(V.intendi(s, "pc_browser_apri", {"url": "https://scarpe-verdolini.test/tempo-libero"})[0] == "pc_browser_clicca", "gli altri indirizzi restano un clic")

# --- che cosa ci va lo dice gia' la spiegazione
WIKI = "Apri Wikipedia nel browser, cerca Sabaudia e dimmi quanti abitanti ha."
for spiega, atteso in (('Clicco sulla casella di ricerca per scrivere "Sabaudia"', "Sabaudia"), ("Clicco sul campo di ricerca e scrivo Sabaudia", "Sabaudia"), ("I click the search box to type 'Sabaudia'", "Sabaudia"),
                       ("Clicco sulla barra per cercare Sabaudia e vedere gli abitanti", "Sabaudia"), ("Clicco sul campo di ricerca per iniziare a scrivere", ""), ("Clicco sul campo di ricerca", ""),
                       ("Clicco per inserire i dati nel campo Nome", ""), ("Apro il campo per scrivere nel campo «Nome»", ""), ("Clicco e scrivo Latina", ""), ("", ""), (None, "")):
    ver(V.da_scrivere(spiega, WIKI) == atteso, f"spiegazione: {spiega}", V.da_scrivere(spiega, WIKI))
s = davanti("Browser di Jack, mano 1: «Wikipedia» (https://www.wikipedia.org/). Per cliccare:\n1. campo di testo: Search Wikipedia\n2. pulsante: Search", "browser_apri", {"mano": 1}, chiesto=WIKI, user_message=WIKI, messages=[])
r = V.intendi(s, "pc_browser_clicca", {"mano": 1, "nome": "Search Wikipedia", "spiegazione": 'Clicco sulla casella di ricerca per scrivere "Sabaudia"'})
ver(r[0] == "pc_browser_scrivi" and r[1]["testo"] == "Sabaudia", "il clic nella casella, spiegato cosi', scrive", r)
r = V.intendi(s, "pc_browser_clicca", {"mano": 1, "nome": "Search", "spiegazione": 'Clicco su Search per cercare "Sabaudia"'})
ver(r[0] == "pc_browser_clicca" and not r[1].get("testo"), "su un pulsante resta un clic", r)
r = V.intendi(s, "pc_browser_clicca", {"mano": 1, "nome": "Search Wikipedia", "spiegazione": 'Clicco per scrivere "Search Wikipedia"'})
ver(r[0] == "pc_browser_clicca", "il nome del campo non e' quello che ci va", r)
s = {**davanti("Browser di Jack, mano 1: «Wikipedia» (https://www.wikipedia.org/). Per cliccare:\n1. pulsante: minimize", "browser_apri", {"mano": 1}), "chiesto": WIKI, "user_message": WIKI, "messages": []}
CLIC = {"mano": 1, "nome": "Search Wikipedia"}
r = V.intendi(s, "pc_browser_clicca", {**CLIC, "spiegazione": "Clicco sul campo di ricerca per scrivere Sabaudia"})
ver(r[0] == "pc_browser_clicca" and r[1]["testo"] == "Sabaudia", "se il campo sta sotto un riquadro lo dice al PC, che sa se e' un campo", r)
t = V.nota(s, "pc_browser_clicca", CLIC, "Browser di Jack, mano 1: «Wikipedia» (…) (CONTROLLO: il cursore e' in «Search Wikipedia», vuoto.). Usa questi numeri…")
ver("pc_browser_scrivi con mano 1, nome «Search Wikipedia» e «testo»" in t, "dopo il clic dice come si scrive anche li'", t)
ver(V.gia_li(s, "pc_browser_clicca", CLIC).startswith("NON RIFATTO") and V.gia_li(s, "pc_browser_clicca", {**CLIC, "nome": "minimize"}) == "" and V.gia_li(s, "pc_browser_clicca", {**CLIC, "testo": "Sabaudia"}) == "",
    "e il secondo clic uguale non si fa; un altro pulsante, o con che cosa scriverci, si'")
for cosa, chiesto, atteso in (("wikipedia.org", WIKI, "https://it.wikipedia.org/w/index.php?search=Sabaudia"), ("https://www.wikipedia.org/", "Vai su Wikipedia e cerca Leonardo da Vinci, poi dimmi quando è nato", "https://it.wikipedia.org/w/index.php?search=Leonardo+da+Vinci"),
                              ("wikipedia", "Cerca su Wikipedia chi era Giulio Cesare e dimmi quando è morto", "https://it.wikipedia.org/"), ("wikipedia.org", "Open Wikipedia and search Rome", "wikipedia.org"),
                              ("https://en.wikipedia.org/wiki/Sabaudia", WIKI, "https://en.wikipedia.org/wiki/Sabaudia"), ("subito.it", WIKI, "subito.it"), ("wikipedia.org", None, "wikipedia.org")):
    ver(V.indirizzo(cosa, chiesto) == atteso, f"{cosa} per «{str(chiesto)[:40]}»", V.indirizzo(cosa, chiesto))

# --- «pc_elementi», e l'ultima cosa toccata e' il sito
s = {**davanti(NEGOZIO, "browser_apri", {"mano": 1}), "chiesto": "Trova le scarpe da corsa su scarpe-verdolini.test", "messages": []}
r = V.intendi(s, "pc_elementi", {"pc": "PC1", "spiegazione": "guardo"})
ver(r == ("pc_browser_elementi", {"pc": "PC1", "spiegazione": "guardo", "mano": 1}), "rivede la pagina, coi suoi numeri", r)
ver(V.intendi(s, "pc_elementi", {"pc": "PC1"})[0] == "pc_elementi", "se lo richiede subito vuole proprio lo schermo")
V.intendi(s, "pc_browser_clicca", {"mano": 1, "numero": 1, "nome": "Corsa"})
ver(V.intendi(s, "pc_elementi", {"pc": "PC1"})[0] == "pc_browser_elementi" and V.intendi(s, "pc_elementi", {"cerca": "Salva"})[0] == "pc_elementi", "dopo un altro gesto nel sito, di nuovo la pagina; con «cerca» no")
for detto in ({**davanti(NEGOZIO, "browser_apri", {"mano": 1}), "chiesto": "Prendi il prezzo dal sito e scrivilo nel gestionale", "messages": []}, {**davanti(), "chiesto": "Apri il sito", "messages": []}, {"messages": [], "chiesto": "x"}):
    ver(V.intendi(detto, "pc_elementi", {"pc": "PC1"})[0] == "pc_elementi", f"si guarda lo schermo: {detto['chiesto']}")

# --- un menu a tendina rimasto su un'altra voce: «ritiro nella sede di Latina», e nel modulo c'era «Sabaudia» (24/12/2026)
PRENOTA = "Su biblioteca-verdolini.test prenota «La luna e i falò» a nome Mario Verdolini, tessera 40712, ritiro nella sede di Latina."
MODULO = ("Browser di Jack, mano 1: «Prenotazione» (https://biblioteca-verdolini.test/prenota). Usa questi numeri:\n1. link: Catalogo\n2. campo di testo: Nome e cognome (contiene «{nome}»)\n"
          "3. campo di testo: Numero di tessera (contiene «{tessera}»)\n4. menu a tendina: Sede del ritiro (contiene «{sede}») (si sceglie tra: {altre})\n5. pulsante: Conferma la prenotazione")


def in_modulo(sede="Sabaudia", altre="Latina, Terracina", chiesto=PRENOTA, scritti=("Mario Verdolini", "40712"), testo=MODULO, toccati=(), **valori):
    s = davanti(testo.format(**{"nome": "Mario Verdolini", "tessera": "40712", "sede": sede, "altre": altre, **valori}), "browser_elementi", {"mano": 1}, chiesto=chiesto)
    s["scritti_pc"], s["toccati_pc"] = list(scritti), set(toccati)
    return s


CONFERMA = {"mano": 1, "numero": 5, "nome": "Conferma la prenotazione"}
s = in_modulo()
r = D.fermo(s, "pc_browser_clicca", CONFERMA, PRENOTA)
ver(r.startswith(D.PRIMA) and "In «Sede del ritiro» c'e' ancora «Sabaudia», e l'utente ha detto «Latina», che e' fra le scelte." in r and "ancora vuoti" not in r and "scritto da nessuna parte" not in r, "la sede e' rimasta su Sabaudia: non parte", r)
ver(D.fermo(s, "pc_browser_clicca", CONFERMA, PRENOTA) == "", "la seconda volta parte: ha ragione lui")
ver(D.fermo(in_modulo("Latina", "Sabaudia, Terracina"), "pc_browser_clicca", CONFERMA, PRENOTA) == "", "scelta quella giusta parte subito")
ver(D.fermo(in_modulo(scritti=("Mario Verdolini", "40712", "Sabaudia")), "pc_browser_clicca", CONFERMA, PRENOTA) == "", "se «Sabaudia» l'ha scelta lui apposta, parte")
r = D.fermo(in_modulo("Scegli una sede", "Sabaudia, Latina"), "pc_browser_clicca", CONFERMA, PRENOTA)
ver("c'e' ancora «Scegli una sede», e l'utente ha detto «Latina»" in r, "anche se il menu dice solo «Scegli»", r)
ver(D.fermo(in_modulo(chiesto="Prenota «La luna e i falò» a nome Mario Verdolini, tessera 40712."), "pc_browser_clicca", CONFERMA, "Prenota «La luna e i falò» a nome Mario Verdolini, tessera 40712.") == "",
    "della sede non ha parlato nessuno: resta com'e'")
LINGUA = MODULO.replace("Sede del ritiro", "Lingua del sito")
ver(D.fermo(in_modulo("Italiano", "Latina, English", testo=LINGUA), "pc_browser_clicca", CONFERMA, PRENOTA) == "", "la lingua e l'ordine della pagina non sono dati della richiesta")
PALESTRA = "Nel programma della palestra rinnova l'abbonamento di Carla Fontana per 3 mesi, ha pagato in contanti."
RINNOVO = ("Finestra «Rinnovo abbonamento». Per cliccare usa pc_clicca_elemento con numero e nome.\n1. testo: Carla Fontana, tessera 0021\n2. menu a tendina: Durata (contiene «1 mese») (si sceglie tra: 3 mesi, 6 mesi, 12 mesi)\n"
           "3. menu a tendina: Pagamento (contiene «Carta») (si sceglie tra: Contanti, Bonifico)\n4. pulsante: Conferma")
s = davanti(RINNOVO, "schermo_clicca_elemento", chiesto=PALESTRA)
s["scritti_pc"], s["toccati_pc"] = [], set()
r = D.fermo(s, "pc_clicca_elemento", {"numero": 4, "nome": "Conferma"}, PALESTRA)
ver("In «Durata» c'e' ancora «1 mese», e l'utente ha detto «3 mesi»" in r and "In «Pagamento» c'e' ancora «Carta», e l'utente ha detto «Contanti»" in r, "anche in un programma: tre mesi, in contanti", r)
ORA = "Prenota un tavolo alle 20.30 del 3 gennaio per 4 persone."
TAVOLO2 = "Browser di Jack, mano 1: «Trattoria» (https://trattoria.test/). Usa questi numeri:\n1. campo di testo: Giorno (contiene «2027-01-03»)\n2. menu a tendina: Ora (contiene «19:30») (si sceglie tra: 20:00, 20:30, 21:00)\n3. menu a tendina: Persone (contiene «2») (si sceglie tra: 1, 3, 4)\n4. pulsante: Prenota"
s = davanti(TAVOLO2, "browser_elementi", {"mano": 1}, chiesto=ORA)
s["scritti_pc"], s["toccati_pc"] = ["3 gennaio"], set()
r = D.fermo(s, "pc_browser_clicca", {"mano": 1, "numero": 4, "nome": "Prenota"}, ORA)
ver("«19:30», e l'utente ha detto «20:30»" in r and "«2», e l'utente ha detto «4»" in r and "«3»" not in r, "20.30 e' 20:30; il 3 di «3 gennaio» non e' il numero delle persone", r)
ver(V.scelte(in_modulo(), "pc_browser_clicca", {"mano": 1}) == {"sede del ritiro": ["Latina", "Terracina"]}, "le voci si ricordano dall'elenco", V.scelte(in_modulo(), "pc_browser_clicca", {"mano": 1}))

# --- il nome di un dato scritto male: il cliente del terzo giro
s = {**davanti(), "quaderno": ragionamento.Quaderno(CLIENTE), "messages": [], "chiesto": CLIENTE, "user_message": CLIENTE}
fatti.clear()
t = asyncio.run(passi_pc.esegui(s, {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Nome", "testro": "Mario"}, {"fai": "scrivi", "nome": "Telefono", "text": "0773 555 0199"},
                                                                 {"fai": "scrivi", "field": "Cliente dal", "testro": "03/11/2026"}, {"azione": "clicca", "nome": "Azienda", "tasto": "sinistro"}]}, uno))
ver(fatti == [("pc_scrivi_testo", "Nome"), ("pc_scrivi_testo", "Telefono"), ("pc_scrivi_testo", "Cliente dal"), ("pc_clicca_elemento", "Azienda")], "«testro», «text», «field»: si capisce", (fatti, t))
s = {**davanti(), "quaderno": ragionamento.Quaderno(CLIENTE), "messages": [], "chiesto": CLIENTE, "user_message": CLIENTE}
fatti.clear()
t = asyncio.run(passi_pc.esegui(s, {"dove": "schermo", "passi": [{"fai": "scrivi", "nome": "Telefono", "testo": ""}, {"fai": "scrivi", "nome": "Azienda"}, {"fai": "clicca", "nome": "Salva"}]}, uno))
ver(("pc_clicca_elemento", "Telefono") not in fatti and ("pc_clicca_elemento", "Azienda") in fatti and "FERMO" in t and "«Telefono»" in t, "un campo di testo senza niente da scriverci non e' una scelta da cliccare", (fatti, t))

# --- il corso di fotografia del 25/12/2026: mancava il nome, e Jack indicava l'altro orario e le offerte che non voleva
CORSO = "Su corsi-verdolini.test iscrivi Giulia Verdolini al corso di fotografia del martedì mattina, telefono 333 5550188. Le offerte non le vuole."
ISCRIZIONE = ("Browser di Jack, mano 1: «Corsi Verdolini» (https://corsi-verdolini.test/iscrizione). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Home\n5. menu a tendina: Corso (contiene «Fotografia») "
              "(si sceglie tra: Scegli un corso, Inglese base, Yoga, Cucina, Ceramica)\n6. scelta: Martedì 10:00 (scelta) [cursore qui]\n7. scelta: Martedì 20:30 (non scelta)\n8. scelta: Giovedì 10:00 (non scelta)\n"
              "9. scelta: Giovedì 20:30 (non scelta)\n10. campo di testo: Nome e cognome (obbligatorio)\n11. campo di testo: Telefono (contiene «333 5550188»)\n12. casella: Voglio ricevere le offerte (non spuntata)\n"
              "13. pulsante: Iscriviti")


def iscrizione(testo=ISCRIZIONE, chiesto=CORSO):
    s = davanti(testo, "browser_clicca", {"mano": 1}, chiesto=chiesto)
    s["scritti_pc"], s["toccati_pc"] = ["333 5550188"], {"telefono"}
    return s


ISCRIVI = {"mano": 1, "numero": 13, "nome": "pulsante: Iscriviti"}
r = D.fermo(iscrizione(), "pc_browser_clicca", ISCRIVI, CORSO)
ver("«Nome e cognome»" in r and "«Giulia Verdolini»" in r and "20:30" not in r and "offerte" not in r, "manca il nome, e solo quello: il sito che si chiama «Corsi Verdolini» non e' averlo scritto", r)
r = D.fermo(iscrizione(ISCRIZIONE.replace("Martedì 10:00 (scelta)", "Martedì 10:00 (non scelta)").replace("Martedì 20:30 (non scelta)", "Martedì 20:30 (scelta)")), "pc_browser_clicca", ISCRIVI, CORSO)
ver("Non spuntate" in r and "«Martedì 10:00»" in r and "Giovedì" not in r, "«martedì mattina» e aveva preso le 20:30: lo dice", r)
SI_OFFERTE = CORSO.replace("Le offerte non le vuole.", "Vuole anche ricevere le offerte.")
r = D.fermo(iscrizione(chiesto=SI_OFFERTE), "pc_browser_clicca", ISCRIVI, SI_OFFERTE)
ver("«Voglio ricevere le offerte»" in r, "se le vuole, la casella manca", r)
for no in ("Le offerte non le vuole", "offerte: no", "niente offerte", "senza offerte", "le offerte no grazie"):
    ver(not D._la_vuole("Voglio ricevere le offerte", D._piano(no)), f"non le vuole: «{no}»")
for si in ("iscrivila anche alle offerte", "vuole le offerte", "le offerte, non dimenticarle"):
    ver(D._la_vuole("Voglio ricevere le offerte", D._piano(si)), f"le vuole: «{si}»")
piena = ISCRIZIONE.replace("Nome e cognome (obbligatorio)", "Nome e cognome (contiene «Giulia Verdolini»)")
ver(D.fermo(iscrizione(piena), "pc_browser_clicca", ISCRIVI, CORSO) == "", "tutto scritto: si preme", D.fermo(iscrizione(piena), "pc_browser_clicca", ISCRIVI, CORSO))
SENZA = "Su corsi-verdolini.test iscrivimi al corso di fotografia del martedì mattina."
r = D.fermo(iscrizione(chiesto=SENZA), "pc_browser_clicca", ISCRIVI, SENZA)
ver("Obbligatori: «Nome e cognome»" in r and "non inventarlo" in r and "campo obbligatorio vuoto" in r, "un campo obbligatorio che l'utente non ha detto: si chiede, non s'inventa", r)
# «manca il nome», e il nome gliel'aveva detto l'utente
FERMA = "Il modulo non è stato ancora inviato: manca il nome e cognome di Giulia Verdolini."
r = D.resta(iscrizione(), FERMA, CORSO)
ver("«Giulia Verdolini»" in r and "«Nome e cognome»" in r and "«Iscriviti» in fondo" in r, "si ferma per un dato che ha gia': lo scrive e finisce", r)
ver(D.resta(iscrizione(piena), FERMA, CORSO) == "" and D.resta(iscrizione(), "Fatto: iscrizione inviata.", CORSO) == "" and D.resta(iscrizione(chiesto=SENZA), "Manca il tuo nome: come ti chiami?", SENZA) == "",
    "tace se c'e' gia', se ha finito, o se il dato non l'ha detto nessuno")
# il testo da scrivere al posto del nome, o nella spiegazione
s = iscrizione()
ver(V.intendi(s, "pc_browser_clicca", {"mano": 1, "numero": 11, "nome": "333 5550188"})[0] == "pc_browser_scrivi", "il numero di telefono al posto del nome del campo: lo scrive", V.intendi(s, "pc_browser_clicca", {"mano": 1, "numero": 11, "nome": "333 5550188"}))
ver(V.intendi(s, "pc_browser_clicca", {"mano": 1, "numero": 10, "nome": "Iscriviti"})[0] == "pc_browser_clicca" and V.intendi(s, "pc_browser_clicca", {"mano": 1, "numero": 10, "nome": "Una cosa mai detta"})[0] == "pc_browser_clicca",
    "se e' il nome di un pulsante, o una cosa che l'utente non ha detto, resta un clic")
nome, dati = V.intendi(s, "pc_browser_clicca", {"mano": 1, "numero": 10, "nome": "campo di testo: Nome e cognome (obbligatorio)", "spiegazione": "Scrivere il nome e cognome Giulia Verdolini nel campo obbligatorio"})
ver(nome == "pc_browser_scrivi" and dati["testo"] == "Giulia Verdolini", "la spiegazione dice che cosa ci va", (nome, dati))
for spiega, vuole in (("Inserisco il numero di telefono di Giulia Verdolini 333 5550188", "333 5550188"), ("Scrivere il telefono nel campo per Giulia Verdolini", ""), ("Clicco sul campo", "")):
    ver(V.da_scrivere(spiega, CORSO) == vuole, f"spiegazione: {spiega}", V.da_scrivere(spiega, CORSO))

# --- il telefono finito nel nome (25/12/2026): la rubrica l'ha salvato, e Jack ha detto fatto
CAMBIA = "Nella Rubrica Facile, che è aperta, cambia il numero di Anna Verdolini: adesso è 333 5550142."
CONTATTO = "Finestra «Modifica contatto». Per cliccare usa pc_clicca_elemento con numero e nome.\n1. campo di testo: Nome (contiene «{}»)\n2. campo di testo: Telefono (contiene «{}»)\n3. campo di testo: Città (contiene «Viterbo»)\n4. pulsante: Salva"


def contatto(nome, telefono, chiesto=CAMBIA, t=CONTATTO):
    s = davanti(t.format(nome, telefono), chiesto=chiesto)
    s["scritti_pc"], s["toccati_pc"] = ["Anna Verdolini", "Modifica", "333 5550142"], {"telefono"}
    return D.fermo(s, "pc_clicca_elemento", {"numero": 4, "nome": "Salva"}, chiesto)


r = contatto("333 55501421", "333 5550101")
ver("In «Nome» c'e' scritto «333 55501421», che e' un numero di telefono" in r and "In «Telefono» c'e' ancora «333 5550101», e l'utente ha detto «333 5550142»" in r, "il numero nel nome, e in «Telefono» quello vecchio: non si salva", r)
for nome, tel, chiesto in (("Anna Verdolini", "333 5550142", CAMBIA), ("Anna Verdolini", "333 55501421", CAMBIA), ("Anna Verdolini", "+39 333 5550142", CAMBIA), ("Anna Verdolini", "3335550142", CAMBIA),
                           ("Anna Verdolini", "333 5550101", "Nella rubrica cambia la città di Anna Verdolini"), ("Anna Verdolini", "333 5550101", "Segna che Anna Verdolini non ha più lo 333 5550109 ma lo 333 5550142")):
    ver(contatto(nome, tel, chiesto) == "", f"questo va bene: {nome}, {tel} — {chiesto[:60]}", contatto(nome, tel, chiesto))
MAIL = CONTATTO.replace("Telefono", "E-mail")
ver("ancora «anna@vecchia.test»" in contatto("Anna Verdolini", "anna@vecchia.test", "Cambia la mail di Anna Verdolini: adesso è anna@verdolini.test", MAIL), "lo stesso con una mail")
ver(contatto("Anna Verdolini", "anna@verdolini.test", "Cambia la mail di Anna Verdolini: adesso è anna@verdolini.test", MAIL) == "", "se e' quella nuova va bene")
# ---- un numero d'ordine, di pratica o una partita IVA non sono il telefono (25/12/2026: «Salva» fermato perche' in «Telefono» c'era quello giusto)
for chiesto, righe in (
        ("Compila il modulo di reso per l'ordine 12345678 e invialo", ["campo di testo: Nome (contiene «Anna Verdi»)", "campo di testo: Telefono (contiene «333 5550101»)", "campo di testo: Numero ordine (contiene «12345678»)", "pulsante: Invia"]),
        ("Registra il cliente Bianchi, partita IVA 01234567890, e salva", ["campo di testo: Ragione sociale (contiene «Bianchi»)", "campo di testo: Partita IVA (contiene «01234567890»)", "campo di testo: Telefono (contiene «0773 555019»)", "pulsante: Salva"]),
        ("Nella scheda di Anna metti il codice pratica 2026118 e salva", ["campo di testo: Nome (contiene «Anna»)", "campo di testo: Cellulare (contiene «333 5550101»)", "campo di testo: Codice pratica (contiene «2026118»)", "pulsante: Salva"])):
    s = {"pc_id": "PC1", "chiesto": chiesto, "user_message": chiesto}
    V.segna(s, "PC1", "schermo_clicca_elemento", {}, {"ok": True, "testo": "Cliccato.\n\nAdesso, finestra «Prova»:\n" + "\n".join(f"{i}. {r}" for i, r in enumerate(righe, 1))})
    r = D.fermo(s, "pc_clicca_elemento", {"nome": righe[-1].split(": ")[1]}, chiesto)
    ver(r == "", f"questo parte: «{chiesto}»", r)

# ---- «tre notti, non due, e le serve la culla» (25/12/2026: finiva tutto nelle note, e la prenotazione restava di due notti e senza culla)
LOCANDA = ("Cliccato «Apri la scheda».\n\nAdesso, finestra «Prenotazione n. 44» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Nome (contiene «Grassi Elena»)\n2. campo di testo: Telefono (contiene «333 5550244»)\n"
           "3. menu a tendina: Camera (contiene «3 - Doppia con balcone») (si sceglie tra: 1 - Singola, 2 - Doppia, 4 - Tripla con balcone)\n4. campo di testo: Arrivo (una data) (contiene «08/01/2027»)\n5. campo di testo: Notti (contiene «2»)\n"
           "6. campo di testo: Persone (contiene «2»)\n7. casella: Colazione (spuntata)\n8. casella: Culla in camera (non spuntata)\n9. campo di testo: Note (contiene «preferisce il piano alto»)\n10. pulsante: Salva\n11. pulsante: Annulla")
NOTTI = "Ho fatto un pasticcio nel programma della locanda: la signora Grassi si ferma tre notti, non due, e le serve la culla. Sistema la sua prenotazione."


def locanda(chiesto, t=LOCANDA, toccati=()):
    s = {"pc_id": "PC1", "chiesto": chiesto, "user_message": chiesto, "toccati_pc": set(toccati)}
    V.segna(s, "PC1", "schermo_clicca_elemento", {}, {"ok": True, "testo": t})
    return s


s = locanda(NOTTI)
r = D.appena_aperta(s, "pc_clicca_elemento", {"nome": "Apri la scheda"}, LOCANDA, NOTTI)
ver("DA SISTEMARE QUI" in r and "In «Notti» c'e' ancora «2», e l'utente ha detto «tre notti»" in r and "«Culla in camera»" in r and "Colazione" not in r and "Persone" not in r, "appena si apre la scheda, che cosa va cambiato e dove", r)
ver(D.appena_aperta(s, "pc_clicca_elemento", {"nome": "Note"}, LOCANDA, NOTTI) == "", "una volta sola")
r = D.fermo(locanda(NOTTI, toccati={"note"}), "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, NOTTI)
ver(r.startswith(D.PRIMA) and "tre notti" in r and "«Culla in camera»" in r, "e se le ha scritte nelle note, «Salva» non parte", r)
FATTA = LOCANDA.replace("Notti (contiene «2»)", "Notti (contiene «3»)").replace("camera (non spuntata)", "camera (spuntata)")
ver(D.fermo(locanda(NOTTI, FATTA), "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, NOTTI) == "", "sistemata, si salva")
for chiesto, si in (("La signora Grassi resta una notte in più", "una notte in piu"), ("Mrs Grassi stays 4 nights", ""), ("La Grassi porta le notti a 5", "notti a 5"), ("Aggiungi un'altra notte alla Grassi", "un'altra notte"), ("Grassi: 2 notti", ""),
                    ("Cambia il telefono della Grassi in 333 5550199", ""), ("Grassi viene per tre notti e Leone per cinque notti", ""), ("La Grassi e le sue due notti: togli la colazione", ""), ("Alla Grassi servono altre 3 notti", ""),
                    ("La Grassi adesso viene in quattro persone", "quattro persone"), ("Grassi, notti: 7", "notti: 7")):
    r = D.fermo(locanda(chiesto), "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, chiesto)
    ver((f"e l'utente ha detto «{si}»" in r) if si else "e l'utente ha detto «" not in r.replace("«333 5550199»", "").replace("e l'utente ha detto .", ""), f"«{chiesto}»: {si or 'niente da dire sui numeri'}", r)
for detto, voce, vuole in (("tre notti, non due, e le serve la culla", "Culla in camera", True), ("non voglio la newsletter", "Newsletter", False), ("senza newsletter e offerte", "Offerte", False), ("non due ma tre, con la culla", "Culla", True),
                           ("non vuole la culla", "Culla", False), ("niente culla, e nemmeno la colazione", "Colazione", False), ("non fuma, e vuole la colazione", "Colazione", True), ("non la culla ma la colazione", "Colazione", True),
                           ("without breakfast, and a crib please", "Crib", True), ("not two but three, and breakfast", "Breakfast", True)):
    ver(D._la_vuole(voce, D._piano(detto)) is vuole, f"«{detto}»: {voce} {'si' if vuole else 'no'}")
t0 = time.time()
for lungo in ("non " * 2000 + "culla", "tre " * 2500 + "notti", "notti " * 1500, "non due, e " * 900 + "culla", "a, e " * 2000):
    D._la_vuole("Culla in camera", lungo[:8000]), D._conta_detta("Notti", lungo[:8000])
ver(time.time() - t0 < 1.5, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

# ---- «togli la colazione e aggiungi la culla» (27/12/2026: il «togli» arrivava fino alla culla; il clic giusto dell'AI tornava rovesciato, e «Salva» restava fermo)
CULLA = LOCANDA.replace("Culla in camera", "Culla")
SCAMBIATE = CULLA.replace("Colazione (spuntata)", "Colazione (non spuntata)").replace("Culla (non spuntata)", "Culla (spuntata)")
for chiesto in ("Alla signora Grassi togli la colazione e aggiungi la culla. Sistema la sua prenotazione.", "La Grassi viene senza colazione e con la culla: sistema la sua prenotazione.", "Grassi: elimina la colazione e tieni la culla"):
    ver(V.intendi(locanda(chiesto, CULLA), "pc_clicca_elemento", {"numero": 8, "nome": "Culla"})[1].get("acceso") is not False, f"il clic sulla culla resta com'e': «{chiesto}»")
    ver(V.intendi(locanda(chiesto, CULLA), "pc_clicca_elemento", {"numero": 7, "nome": "Colazione"})[1].get("acceso") is False, "quello sulla colazione puo' solo toglierla")
    r = D.fermo(locanda(chiesto, SCAMBIATE), "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, chiesto)
    ver(r == "", "colazione tolta e culla messa: «Salva» parte", r)
    r = D.fermo(locanda(chiesto, CULLA), "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, chiesto)
    ver(r.startswith(D.PRIMA) and "l'utente non le vuole: «Colazione»" in r, "finche' la colazione e' spuntata, no", r)
chiesto = "Alla signora Grassi togli la colazione e la culla. Sistema la sua prenotazione."
r = D.fermo(locanda(chiesto, SCAMBIATE), "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, chiesto)
ver(V.intendi(locanda(chiesto, CULLA), "pc_clicca_elemento", {"numero": 8, "nome": "Culla"})[1].get("acceso") is False and r.startswith(D.PRIMA) and "l'utente non le vuole: «Culla»" in r, "«togli la colazione e la culla»: tutte e due, come prima", r)

# ---- detto a voce, coi ripensamenti: «la camera diciamo la quattro, no, la quattro l'ho promessa, mettili nella sei» (25/12/2026: ha messo la 7, e una culla che non voleva nessuno)
NUOVA = ("Cliccato «Nuova prenotazione».\n\nAdesso, finestra «Nuova prenotazione» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Nome [cursore qui]\n2. campo di testo: Telefono\n"
         "3. menu a tendina: Camera (si sceglie tra: 1 - Singola, 2 - Doppia, 3 - Doppia con balcone, 4 - Tripla con balcone, 5 - Doppia, 6 - Tripla, 7 - Familiare)\n4. campo di testo: Arrivo (una data) (contiene «25/12/2026»)\n"
         "5. campo di testo: Notti (contiene «1»)\n6. campo di testo: Persone (contiene «2»)\n7. casella: Colazione (non spuntata)\n8. casella: Culla in camera (non spuntata)\n9. campo di testo: Note\n10. pulsante: Salva\n11. pulsante: Annulla")
VOCE = ("allora mettimi una prenotazione nuova a nome verdolini telefono 333 5550163 arrivano giovedì quattordici gennaio anzi no aspetta venerdì quindici sì venerdì e si fermano due notti sono in tre e la camera diciamo "
        "la quattro no la quattro l'ho promessa mettili nella sei ah e vogliono la colazione ecco tutto")
r = D.appena_aperta(locanda(VOCE, NUOVA), "pc_clicca_elemento", {"nome": "Nuova prenotazione"}, NUOVA, VOCE)
ver("In «Camera» c'e' «niente», e l'utente ha detto «6 - Tripla»" in r and "«Colazione»" in r and "Culla" not in r and "due notti" in r and "In «Persone» c'e' ancora «2», e l'utente ha detto «in 3»" in r, "la camera col suo numero, la colazione si', la culla no", r)
SETTE = NUOVA.replace("Camera (si sceglie tra: 1 - Singola, 2 - Doppia, 3 - Doppia con balcone, 4 - Tripla con balcone, 5 - Doppia, 6 - Tripla, 7 - Familiare)", "Camera (contiene «7 - Familiare») (si sceglie tra: 1 - Singola, 2 - Doppia, "
                       "3 - Doppia con balcone, 4 - Tripla con balcone, 5 - Doppia, 6 - Tripla)").replace("Notti (contiene «1»)", "Notti (contiene «2»)").replace("Persone (contiene «2»)", "Persone (contiene «3»)").replace(
    "Nome [cursore qui]", "Nome (contiene «Verdolini»)").replace("Telefono\n", "Telefono (contiene «333 5550163»)\n").replace("Arrivo (una data) (contiene «25/12/2026»)", "Arrivo (una data) (contiene «15/01/2027»)").replace("Colazione (non spuntata)", "Colazione (spuntata)")
s = locanda(VOCE, SETTE, toccati={"nome", "telefono", "notti", "persone", "arrivo", "colazione"})
s["scritti_pc"] = ["Verdolini", "333 5550163", "7 - Familiare", "15/01/2027", "2", "3"]
r = D.fermo(s, "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, VOCE)
ver(r.startswith(D.PRIMA) and "In «Camera» c'e' ancora «7 - Familiare», e l'utente ha detto «6 - Tripla»" in r and "Culla" not in r, "l'ha scelta l'AI, ma non e' quella che ha detto lui: «Salva» non parte", r)
SEI = SETTE.replace("(contiene «7 - Familiare»)", "(contiene «6 - Tripla»)").replace("5 - Doppia, 6 - Tripla)", "5 - Doppia, 7 - Familiare)")
s = locanda(VOCE, SEI, toccati={"nome", "telefono", "notti", "persone", "arrivo", "colazione"})
s["scritti_pc"] = ["Verdolini", "333 5550163", "6 - Tripla", "15/01/2027", "2", "3"]
ver(D.fermo(s, "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, VOCE) == "", "con la sei parte", D.fermo(s, "pc_clicca_elemento", {"numero": 10, "nome": "Salva"}, VOCE))
VOCI = [f"{i} - {n}" for i, n in enumerate(("Singola", "Doppia", "Doppia con balcone", "Tripla con balcone", "Doppia", "Tripla", "Familiare"), 1)]
for detto, giusta, quante in (("mettili nella camera 5", "5 - Doppia", 1), ("la camera numero due va bene", "2 - Doppia", 1), ("camera tre o camera quattro, vedi tu", "", 2), ("una camera per tre persone", "", 0), ("la camera costa 7 euro in meno", "", 0),
                              ("una camera qualsiasi", "", 0), ("prenota per la famiglia", "", 0), ("room 4 please, the room with a view", "", 0), ("camera 9", "", 0), ("la camera la prendono alle 6", "", 0)):
    g, tutte = D.numerata("Camera", VOCI, D._piano(detto))
    ver(g == giusta and len(tutte) == quante, f"«{detto}»: {giusta or 'non si sa'}", (g, tutte))
ver(D.numerata("Room", VOCI, "room 4 please")[0] == VOCI[3] and D.numerata("Camera", ["Singola", "Doppia", "Tripla"], "la camera due") == ("", []) and D.numerata("Camera", [], "") == ("", []), "in inglese; senza numeri nelle voci no")
t0 = time.time()
D.numerata("Camera", VOCI, "camera la due no " * 400), D.numerata("Camera", VOCI, "la " * 3000), D._la_cosa("in " * 2000, {})
ver(time.time() - t0 < 1, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

# ---- «vengo alle 16», e il campo dell'orario o delle note e' vuoto (25/12/2026)
RITIRO = ("Cliccato «Ritiro».\n\nAdesso, finestra «Ritiro» (usa questi numeri con pc_clicca_elemento):\n1. campo di testo: Nome (contiene «Verdolini»)\n2. campo di testo: Quantità (contiene «3»)\n3. campo di testo: Note\n4. pulsante: Conferma il ritiro")
DETTO = "Fissa il ritiro di 3 pacchi per Verdolini, passo alle sedici"
salva = {"numero": 4, "nome": "Conferma il ritiro"}
s = locanda(DETTO, RITIRO, toccati={"nome", "quantita"})
r = D.fermo(s, "pc_clicca_elemento", salva, DETTO)
ver(r.startswith(D.PRIMA) and "«alle 16»" in r and "«Note»" in r and D.fermo(s, "pc_clicca_elemento", salva, DETTO) == "", "l'ora detta e scritta da nessuna parte ferma il pulsante, una volta", r)
for testo, chiesto, perche in ((RITIRO.replace("Note\n", "Note (contiene «passo alle 16:00»)\n"), DETTO, "c'e' nelle note"), (RITIRO.replace("3. campo di testo: Note", "3. scelta: 16:00 (scelta)\n5. campo di testo: Note"), DETTO, "l'ha scelta fra gli orari"),
                               (RITIRO.replace("Note", "Colore"), DETTO, "non c'e' un campo dove metterla"), (RITIRO, "Fissa il ritiro di 3 pacchi per Verdolini, entro le 16 devo uscire", "«entro le 16» e' un'altra cosa")):
    r = D.fermo(locanda(chiesto, testo, toccati={"nome", "quantita"}), "pc_clicca_elemento", salva, chiesto)
    ver("alle 16" not in r and "le 16" not in r, f"l'ora non manca: {perche}", r)
# quello che ha trovato il controllo indipendente: l'ora c'era gia' scritta in un altro modo, non era quella del ritiro, o non si vedeva perche' detta a parole
def ritiro(detto, *campi):
    voci = ["campo di testo: Nome (contiene «Verdolini»)", "campo di testo: Quantità (contiene «3»)", *campi, "campo di testo: Note"]
    testo = "Cliccato «Ritiro».\n\nAdesso, finestra «Ritiro» (usa questi numeri con pc_clicca_elemento):\n" + "\n".join(f"{i}. {v}" for i, v in enumerate([*voci, "pulsante: Conferma il ritiro"], 1))
    return D.fermo(locanda(detto, testo, toccati={"nome", "quantita"}), "pc_clicca_elemento", {"numero": len(voci) + 1, "nome": "Conferma il ritiro"}, detto)


BASE = "Prenota il ritiro di 3 teglie a nome Verdolini"
for detto, campi in ((", passo alle 16 e 30", ("campo di testo: Ora (contiene «16:30»)",)), (", passo alle 5 meno un quarto", ("campo di testo: Ora (contiene «16:45»)",)), (", passo alle 16", ("campo di testo: Ora (contiene «16»)",)), (", passo alle cinque e mezza", ("campo di testo: Ora (contiene «17:30»)",)),
                     (", passo alle 16", ("menu a tendina: Fascia (contiene «Pomeriggio (15-18)»)",)), (", passo alle 16", ("menu a tendina: Quando (contiene «Pomeriggio»)",)), (", passo alle 4, anzi alle 5", ("campo di testo: Ora (contiene «17:00»)",)), (", sbrigati che alle 5 esco", ()), (". Chiudono alle 20", ()),
                     (", e ricordamelo domani alle 9", ()), (", è per la festa delle 3 mamme della classe", ()), (", alle 9 ho riunione", ()), (". Il negozio apre alle 8", ()), (", ho il treno alle 7", ())):
    r = ritiro(BASE + detto, *campi)
    ver("non scritto da nessuna parte" not in r, f"«{detto.strip(' ,.')}»: non manca niente", r)
for detto, voglio in ((", passo alle 4, anzi alle 5", "«alle 5»"), (", passo alle sei", "«alle 6»"), (", passo all'una", "«alle 1»"), (", passo verso le 5", "«verso le 5»"), (", passo dopo le 5", "«dopo le 5»"), (", passo a mezzogiorno", "«alle 12»"), (" per le 5", "«per le 5»"), (", vengo alle cinque e mezza", "e mezza»")):
    r = ritiro(BASE + detto)
    ver(voglio in r and "alle 4»" not in r, f"«{detto.strip(' ,.')}»: va scritta, {voglio}", r)
ver("«alle 5»" in ritiro(BASE + ", passo alle 5", "campo di testo: Ora (contiene «16:00»)"), "nel campo dell'ora ce n'e' un'altra", ritiro(BASE + ", passo alle 5", "campo di testo: Ora (contiene «16:00»)"))
from app import fine_lavoro as FL, ha_risposto as HR  # noqa: E402
ver(not any(x.search("Guarda o cambia il tuo ordine") for x in (FL._CHIUDE, HR._FINALE, HR._SALVA)) and all(x.search(b) for x in (FL._CHIUDE, HR._FINALE, HR._SALVA) for b in ("Guardar", "Guardar cambios", "Salva")), "«Guarda o cambia il tuo ordine» e' un link per guardare, «Guardar» salva")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
