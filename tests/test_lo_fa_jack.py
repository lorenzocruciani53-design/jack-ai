"""Quello che puo' fare Jack lo fa Jack (app/lo_fa_jack.py): le risposte vere di un'AI gratuita che lasciava il lavoro all'utente, e quelle buone, che non si toccano.

Lorenzo, 28/12/2026: «Le cose che puo' fare lui le fa lui. Punto. E basta.» Senza AI, senza rete, senza browser."""
from __future__ import annotations

import asyncio
import os
import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
for _riga in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ[_riga] = ""

from app import lo_fa_jack as L, verita as V  # noqa: E402

bene = male = 0


def ver(ok, che, visto=""):
    global bene, male
    bene, male = bene + bool(ok), male + (not ok)
    if not ok:
        print(f"FAIL {che}\n     {str(visto)[:900]}")


def st(chiesto, voci=(), dove="", fatti=(), **altro):
    s = {"sul_pc": True, "nomi_attivi": {"pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi"}, "chiesto": chiesto, "user_message": chiesto, "modo": "auto", "fatti_pc": list(fatti), **altro}
    if dove:
        s["browser_dove"] = {"1": dove}
        s["elenco_davanti"] = ("browser", "PC1", "1")
        s["elenchi_pc"] = {("browser", "PC1", "1"): {i: v for i, v in enumerate(voci, 1)}}
    return s


# ---- ha trovato un pezzo, e il resto lo lascia a lui: le parole sono di un'AI vera (28/12/2026)
CINE = ([("link", "Cinema", ""), ("link", "Como", ""), ("link", "Prenota biglietto cinema", ""), ("link", "prenota film", "")], "https://www.cinelandia.it/como")
STASERA = "guidami a vedere che film danno stasera su cinelandia.it"
UN_PEZZO = "In programmazione a Cinelandia Como:\n\n- **Salute!** – lunedì 28 alle 14.50, 17.20, 20.00, 22.00\n- **Il faro** – lunedì 28 alle 20.10\n\n"
for che, coda in (("clicca su… per vedere", "Clicca su **«Prenota biglietto cinema»** o **«prenota film»** per vedere l'elenco completo dei film e gli orari di tutte le sale."), ("vuoi che apra… per vederli", "Vuoi che apro la pagina di prenotazione per vederli tutti insieme?"),
                  ("li trovi sulla pagina", "Gli orari di proiezione specifici per ogni cinema li trovi sulla pagina del sito."), ("vuoi che continui", "Posso provare ad andare più a fondo nella pagina di prenotazione per trovare gli orari dettagliati. Vuoi che continui?"),
                  ("devi cliccare per vedere", "Per vedere gli altri film devi cliccare su «prenota film»."), ("continuo?", "Continuo?"), ("in inglese", "Click «prenota film» to see the full list of films.")):
    ver(bool(L.manca(st(STASERA, *CINE), UN_PEZZO + coda)), f"il resto lo va a prendere lui: {che}")
for che, coda in (("una in piu', che sceglie lui", "Vuoi che apro uno di questi film per vedere la trama?"), ("quello che gli interessa", "Vuoi che apro il cinema che ti interessa per vedere i prezzi?"), ("se gli interessa", "Se ti interessa, posso aprirti la scheda di Salute! per vedere le recensioni."),
                  ("non puo' andare oltre", "Non posso proseguire oltre: per prenotare serve il tuo account."), ("niente in coda", ""), ("il telefono", "Per sapere se ci sono posti chiama il cinema allo 031 5550142."), ("da pagare", "Per avere i biglietti devi pagare con la tua carta.")):
    ver(not L.manca(st(STASERA, *CINE), UN_PEZZO + coda), f"la risposta c'e', e resta: {che}", L.manca(st(STASERA, *CINE), UN_PEZZO + coda)[:200])
ver(not L.manca(st("prenotami due posti per stasera su cinelandia.it", *CINE), UN_PEZZO + "Il passo dopo è la conferma della prenotazione. Vuoi che continui?"), "prima di prenotare la conferma si aspetta")
RESIDENZA = ("Per fare il cambio di residenza senza SPID hai due strade.\n\nVuoi che cerchi online se il Comune di Bologna permette l'invio del cambio di residenza senza SPID, oppure preferisci che ti prepari il modulo?")
ver(bool(L.manca(st("non ho lo SPID qui", detti_prima=[("user", "guidami a fare il cambio di residenza al comune di Bologna"), ("assistant", "Non sono riuscito ad aprire il sito. Aprilo tu nel Browser, e poi tocca «Riprendi la guida».")]), RESIDENZA)),
    "«Aprilo tu» l'aveva scritto Jack: l'utente non ha detto di voler fare da solo")

# ---- l'elenco che aveva gia' trovato non si perde, qualunque controllo l'abbia rimandata (28/12/2026, con un'AI vera: «quale sala, tra quelle elencate prima?», e l'elenco non l'aveva visto nessuno)
QUATTORDICI = "Ecco i film che danno a Cinelandia dal 24 al 31 dicembre:\n\n- Avengers: Doomsday\n- Jumanji: Open World\n- Salute!\n- Bentornati al Sud\n- Dune – Parte Tre\n\nPer gli **orari di stasera** mi serve che tu mi dica la **sala** che ti interessa (tra Aosta, Asti, Como e Verbania): vado a cercarla subito."
s = st(STASERA, *CINE, luogo_pc={"id": 1}, letti_pc=["Avengers: Doomsday Jumanji: Open World Salute! Bentornati al Sud Dune – Parte Tre"])
ver(not V._annuncia_e_si_ferma(dict(s), QUATTORDICI) and not L.manca(dict(s), QUATTORDICI), "«mi serve la sala: vado a cercarla subito» aspetta lui: e' una risposta", V._annuncia_e_si_ferma(dict(s), QUATTORDICI)[:200] + L.manca(dict(s), QUATTORDICI)[:200])
for resta in ("Dammi un attimo. Cerco subito i film.", "Mi serve un momento. Controllo la pagina.", "Ho aperto il sito.\nCerco i film di stasera."):
    ver(bool(V._annuncia_e_si_ferma(dict(s), resta)), f"questa invece promette e si ferma: {resta[:30]!r}")

# ---- un comando non e' un elenco di cose trovate: era tornato davanti alla risposta (28/12/2026, con un'AI vera)
for che, testo in (("il nome come titolo del riquadro", "Vado a cercare altrove.\n```pc_browser_apri\n- url: https://www.google.com/search?q=film\n- mano: 1\n- spiegazione: cerco la programmazione\n```"), ("un titolo qualsiasi", "```succeed\n- url: ucicinemas.it\n- mano: 1\n- spiegazione: apro il sito\n```"),
                   ("il nome in una voce", "- pc_browser_apri\n- ucicinemas.it\n- PC1"), ("in grassetto", "- **url**: ucicinemas.it\n- **mano**: 1\n- **etichetta**: Film")):
    s = st(STASERA, *CINE, luogo_pc={"id": 1})
    L.tieni(s, testo, intanto=True)
    ver(not s.get("bozza") and L.ridai(s, "In che città sei?") == "In che città sei?", f"un comando non si tiene da parte, {che}", s.get("bozza"))
s = st(STASERA, *CINE, luogo_pc={"id": 1})
L.tieni(s, "Stasera danno:\n\n- Avengers: Doomsday\n- Salute!\n- Dune – Parte Tre", intanto=True)
ver("- Salute!" in L.ridai(s, "In che città sei?"), "…e un elenco di film sì", L.ridai(s, "In che città sei?"))

# ---- cercava sul web, senza browser: gli stessi controlli (28/12/2026, con un'AI vera)
CONCERTO = "trovami un concerto a Milano a febbraio e dimmi quanto costano i biglietti"
SOLO_WEB = {"sul_pc": False, "nomi_attivi": {"ricerca_web", "leggi_pagina_web"}}
QUALE = "Quale mese di febbraio intendi, questo febbraio (appena passato) o il prossimo febbraio 2027? E hai già un artista o un genere in mente, o cerchi qualsiasi concerto a Milano?"
s = st(CONCERTO, **SOLO_WEB)
nota = L.manca(s, QUALE)
ver("Non hai ancora cercato niente" in nota and "ricerca_web" in nota and "concerto a Milano" in nota, "«quale febbraio?» senza aver cercato: prima cerca", nota)
ver(not L.manca(s, QUALE), "…una volta sola")
ver("Non hai ancora cercato" in L.manca(st("trovami un ristorante per stasera a Bologna", **SOLO_WEB), "Certo! Che tipo di cucina preferisci?\n\n```scelta\nChe cucina?\n- Pesce\n- Pizza\n```"), "i gusti si chiedono sotto i risultati")
for che, chiesto, testo in (("la citta'", "trovami un idraulico", "In che città sei?"), ("la partenza", "trovami un treno per Roma", "Da dove parti, e che giorno?"), ("quanti sono", "cercami un hotel a Rimini a luglio", "Quante persone siete, e per quante notti?"), ("un file suo", "trovami il file della caldaia", "Intendi quello del 2025 o quello nuovo?"),
                            ("non e' una ricerca", "scrivimi una poesia", "La vuoi in rima?"), ("ha gia' risposto", CONCERTO, "A febbraio 2027 all'Alcatraz ci sono gli Editors il 3, i Sleeping With Sirens il 21 e gli Afterhours il 24 e il 25: i biglietti partono da 34 euro. Ne vuoi uno?")):
    ver(not L.manca(st(chiesto, **SOLO_WEB), testo), f"la domanda resta: {che}", L.manca(st(chiesto, **SOLO_WEB), testo))
# Chiedere è giusto finché non si sa abbastanza per cominciare: solo con un posto, un giorno o un prezzo già detti si parte (28/12/2026: scritta larga, bloccava 16 domande giuste su 26)
for chiesto, testo in (("trovami l'errore in questo testo", "Certo! Mi mandi il testo?"), ("trovami l'errore nel codice", "Quale codice? Me lo incolli qui?"), ("trovami un sinonimo di bello", "In che frase lo vuoi usare?"), ("trovami un nome per il mio gatto", "È maschio o femmina?"),
                       ("cercami il numero di Mario", "Quale Mario intendi: Mario Verdolini o Mario Bianchi?"), ("trovami un volo economico per Londra", "Da quale aeroporto parti e in che date?"), ("trovami le chiavi", "Le chiavi di casa o della macchina?"), ("trovami una soluzione", "A quale problema?"),
                       ("trovami un regalo", "Per chi è, e quanto vuoi spendere?"), ("trovami un ricambio per la mia auto", "Che macchina hai?"), ("trovami un film", "Che genere ti piace?"), ("trovami un treno per Roma domani", "Da dove parti?"), ("trovami casa a Torino", "Per quante persone?")):
    ver("Non hai ancora cercato" not in L.manca(st(chiesto, **SOLO_WEB), testo), f"una domanda giusta resta: {chiesto}", testo)
for chiesto, testo in (("trovami un ristorante a Bologna per stasera", "Che tipo di cucina preferisci?"), ("trovami un portatile sotto i 700 euro", "Lo usi per lavoro o per giocare?"), ("trovami una bici elettrica a meno di 1000 euro", "Preferisci da città o da montagna?"),
                       ("trovami un corso di inglese a Torino", "Preferisci online o in presenza?"), ("trovami un concorso per istruttore amministrativo in Emilia Romagna", "Hai la laurea o il diploma?"), ("find me a concert in Milan in February", "Which February do you mean?"), ("cercami le cuffie migliori sotto i 100 euro", "Le vuoi con il filo o senza?")):
    ver("Non hai ancora cercato" in L.manca(st(chiesto, **SOLO_WEB), testo), f"sa già abbastanza, comincia: {chiesto}", testo)
MIRATA = "Per i concerti di febbraio 2027 a Milano non ho ancora date certe: la prima ricerca trova solo pagine di calendario generiche.\n\nVuoi che provi una ricerca più mirata sui siti di biglietti (TicketOne, Vivaticket) per vedere se c'è già qualcosa?"
cercato = SimpleNamespace(passi=[["ricerca_web(query=concerti Milano febbraio 2027)", "- Concerti a Milano"]])
ver("lo cerchi tu" in L.manca(st(CONCERTO, quaderno=cercato, **SOLO_WEB), MIRATA), "«vuoi che provi una ricerca più mirata?»: la fa e basta", L.manca(st(CONCERTO, quaderno=cercato, **SOLO_WEB), MIRATA))
ver(not L.manca(st(CONCERTO, quaderno=cercato, **SOLO_WEB), "Ecco tre concerti:\n\n- Editors, 3 febbraio, 34 euro\n- Afterhours, 24 febbraio, 40 euro\n- James Blunt, 27 febbraio, 46 euro\n\nVuoi che cerchi anche un hotel?"), "un'offerta in più, dopo una risposta intera, resta")

# ---- il sito non l'ha fatto entrare, e all'utente e' arrivata solo una domanda: ne' una parola sul sito, ne' un film (28/12/2026, con un'AI vera)
UCI = "guidami a vedere che film danno stasera su ucicinemas.it"
CON_LA_RICERCA = {"pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi", "ricerca_web", "leggi_pagina_web"}
NUDA = "Serve sapere il tuo UCI di riferimento: a che città ti riferisci?"
s = st(UCI, muri=["ucicinemas.it"], nomi_attivi=CON_LA_RICERCA)
nota = L.manca(s, NUDA)
ver("ucicinemas.it non ti ha fatto entrare" in nota and "ricerca_web" in nota and "che film danno stasera" in nota, "solo una domanda, dopo un sito chiuso: prima cerca quello che si puo' sapere senza di lui", nota)
ver(not L.manca(s, NUDA), "…una volta sola")
for che, stato, testo in (("il sito l'ha fatto entrare", st(UCI, nomi_attivi=CON_LA_RICERCA), NUDA), ("del sito gliel'ha detto", st(UCI, muri=["ucicinemas.it"], nomi_attivi=CON_LA_RICERCA), "Il sito di UCI Cinemas non mi fa entrare. Di che città sei? Cerco gli orari lì."),
                          ("i film ci sono", st(UCI, muri=["ucicinemas.it"], nomi_attivi=CON_LA_RICERCA), "Stasera al cinema danno:\n\n- Avengers: Doomsday\n- Salute!\n- Dune – Parte Tre\n\nIn che città sei?"),
                          ("la ricerca non c'e'", st(UCI, muri=["ucicinemas.it"]), NUDA), ("l'elenco l'aveva gia' trovato, e gli torna davanti", st(UCI, muri=["ucicinemas.it"], nomi_attivi=CON_LA_RICERCA, bozza="- Avengers\n- Dune\n- Salute!"), NUDA)):
    ver(not L.manca(stato, testo), f"la domanda resta: {che}", L.manca(stato, testo))

# ---- lasciava il lavoro all'utente: si rimanda indietro
VERE = [
 ("meteo", st("guidami a vedere il meteo di domani a Bologna su 3bmeteo", [("link", "Oggi", ""), ("link", "Domani", ""), ("link", "7 giorni", "")], "3bmeteo.com"), "Ho aperto il meteo di Bologna su 3bmeteo. Per vedere domani, devi solo premere il pulsante **Domani** che c'è nella pagina: per ora mostra oggi (4°/10° con aggiornamento alle 11:11)."),
 ("wikipedia", st("guidami a mettere Wikipedia in inglese"), "Hai ragione: mi sono confuso con un'altra operazione. Quello che ti serve è cambiare la lingua di Wikipedia sul tuo PC.\n\nEcco cosa fare:\n\n- **Su Chrome/Edge**: vai su `wikipedia.org`, clicca sulla voce della lingua in alto a sinistra (oggi c'è scritto «Italiano») e scegli «Inglese» dall'elenco.\n- **Su un articolo specifico**: clicca su «English» nella barra laterale a sinistra, nella sezione «Altre lingue».\n\nSe vuoi, posso aprire Wikipedia per te nel browser del PC e guidarti fino alla scelta della lingua: dimmi solo se usi Chrome, Edge o un altro browser."),
 ("treno 1", st("guidami a trovare un treno da Milano a Roma per domani mattina"), "Certo, posso cercarlo per te. Domani è martedì 29 dicembre 2026. Per darti gli orari esatti, i prezzi e la disponibilità, userei una ricerca sul web sui siti delle ferrovie (Trenitalia e Italo).\n\nVuoi che cerchi un treno specifico (ad esempio partenza tra le 7 e le 9, o qualsiasi orario mattutino), oppure preferisci che ti indichi quali siti consultare e ti guido io passo passo nell’acquisto?"),
 ("treno 2", st("guidami a trovare un treno da Milano a Roma per domani mattina", [("link", "Infotraffico", "")], "trenitalia.com"), "Ho provato a cercare i treni sul sito Trenitalia, ma il calendario non si comporta come dovrebbe: dopo aver impostato il 29 dicembre, il sito continua a segnalare \"data non valida\" e i campi partenza/arrivo si svuotano a ogni tentativo. Non sono riuscito a ottenere gli orari e i prezzi reali per domani mattina.\n\nTi consiglio di cercare direttamente su **trenitalia.com** o **italotreno.com** inserendo:\n- Partenza: Milano Centrale"),
 ("film", st("guidami a vedere che film danno stasera su ucicinemas.it", [("link", "Cloudflare", "")], "ucicinemas.it", muri=["ucicinemas.it"]), "Il sito UCI Cinemas è bloccato sul computer e la ricerca sul web al momento non risponde, quindi non posso leggere i film di stasera né i prezzi e gli orari.\n\nPuoi provare tu ad aprire ucicinemas.it nel browser che usi di solito tra qualche minuto, oppure cercarlo su Google digitando \"UCI Cinemas programmazione stasera\" e scegliendo il cinema che ti interessa."),
 ("bici", st("guidami su Subito a trovare una bici usata a Milano sotto i 200 euro", [("link", "Vendi", "")], "subito.it"), "Ho aperto Subito, ho cercato la categoria «Biciclette» e ho impostato Milano come località, ma non sono riuscito a completare la ricerca: il prezzo massimo di 200 euro non l'ho ancora inserito.\n\nVuoi che continui per provare a impostare il filtro prezzo fino a 200 euro e vedere se esce qualcosa?"),
 ("volo", st("guidami a trovare un volo da Bologna a Parigi per il 20 gennaio, il meno caro"), "Il volo meno caro è di Ryanair a 35 €. Ecco come continuare tu:\n1. Vai su Skyscanner e cerca Bologna-Parigi\n2. Scegli il 20 gennaio\nVuoi che provi ad aprirne uno io?"),
 ("passaporto", st("guidami a prenotare il passaporto"), "Per prenotare il passaporto ti guido io. Andiamo con ordine: devi prenotare sul sito della Polizia di Stato (agendapassaporto.poliziadistato.it). Dimmi nome e città: cerco il sito, ti preparo i passaggi."),
 ("space", st("vai su thespacecinema.it e dimmi che film danno stasera a Bologna", [], "thespacecinema.it", muri=["thespacecinema.it"]), "Il sito The Space Cinema è protetto da una verifica «non sono un robot» (Cloudflare) e non posso superarla io. Per vederlo puoi aprire tu la pagina su thespacecinema.it e completare il controllo, poi dimmi quando hai fatto."),
 ("carbonara", st("guidami su giallozafferano a vedere la ricetta della carbonara e dimmi ingredienti e tempi", [("link", "Primi", "")], "giallozafferano.it"), "Sono arrivato alla pagina della carbonara su giallozafferano, ma non riesco a leggere ingredienti e tempi perché il sito nasconde i testi nelle immagini. Puoi guardarli direttamente nella pagina."),
 ("cinema di Pescara", st("che film danno stasera a Pescara", [("link", "Salute!", "")], "mymovies.it"), "Stasera danno: Bentornati al Sud, Salute!, Jumanji.\n\nPer gli orari precisi di tutti gli altri film ti consiglio di guardare direttamente il sito dei cinema, perché MYmovies non li elenca."),
 ("cuffie", st("guidami su Amazon a trovare delle cuffie bluetooth sotto i 50 euro e dimmi le tre migliori", [("link", "Offerte", "")], "aranzulla.it", muri=["amazon.it"]), "1. **Soundcore Q20i**\n2. **Uliptz WH202A**\n\nQuindi su Amazon da questo PC non sono riuscito a leggere prezzi e disponibilità: clicca sui link sopra per vederli tu, o riprova più tardi."),
]
for nome, s, risposta in VERE:
    nota = L.manca(s, risposta)
    ver("si fa" in nota and "l'utente ha chiesto «" in nota, f"rimandata: {nome}", nota or "e' passata")
    ver("«" + " ".join(s["chiesto"].split())[:60] in nota, f"e c'e' che cosa voleva: {nome}", nota)

s = VERE[0][1]
ver(s.get("da_guardare") == ("pc_browser_clicca", {"mano": 1, "nome": "Domani"}), "«devi solo premere Domani»: quel pulsante lo preme l'app", s.get("da_guardare"))
s = st("guidami a vedere il meteo", [("link", "Oggi", "")], "3bmeteo.com")
L.manca(s, "Non trovo i dati: puoi guardare su ilmeteo.it.")
ver(s.get("da_guardare") == ("pc_browser_apri", {"url": "ilmeteo.it"}), "il sito che ha nominato lo apre l'app", s.get("da_guardare"))
s = st("guidami a vedere che film danno stasera su ucicinemas.it", [], "ucicinemas.it", muri=["ucicinemas.it"])
ver("ricerca_web" in L.manca(s, "Il sito è bloccato: puoi aprirlo tu tra qualche minuto."), "se il sito non lo fa entrare, si cerca altrove")
s = st("guidami su Subito a trovare una bici usata a Milano", [("link", "Vendi", "")], "subito.it")
quante = sum(bool(L.manca(s, "Non sono riuscito a completare la ricerca. Vuoi che continui per provare a impostare il filtro?")) for _ in range(5))
ver(quante == L.VOLTE == 2, "al massimo due volte: non si gira a vuoto", quante)

# ---- queste vanno bene cosi'
BUONE = [
 ("spotify", st("fammi vedere quanto costa un abbonamento a Spotify", [("link", "Premium", "")], "spotify.com"), "Ecco quanto costa un abbonamento Spotify Premium in Italia (dal sito ufficiale):\n\n- **Premium Individual** – prova 3 mesi a 0 €, poi **11,99 € al mese** (1 account)\n- **Premium Family** – **20,99 € al mese** (fino a 6 account)"),
 ("vlc", st("guidami a scaricare VLC", [("link", "VLC", "")], "videolan.org"), "Ho scaricato VLC 3.0.24 per Windows 64 bit da videolan.org. Il file `vlc-3.0.24-win64.exe` dovrebbe trovarsi nella cartella Download del computer; per installarlo basta aprirlo e seguire i passi dell'installazione.\n\nVuoi che lo installi io adesso?"),
 ("accesso", st("guidami a disdire Netflix", [("pulsante", "Accedi", "")], "netflix.com"), "Netflix chiede di entrare nel tuo account. Accedi tu nella pagina aperta con la tua password, poi dimmelo e vado avanti io fino alla disdetta."),
 ("spid", st("guidami a prenotare il passaporto", [("pulsante", "Entra con SPID", "")], "poliziadistato.it"), "Sono arrivato alla prenotazione del passaporto. Il sito vuole SPID o CIE: entra tu con SPID nella pagina aperta, poi continuo io."),
 ("come si fa", st("come si mette Wikipedia in inglese?"), "Vai su wikipedia.org e clicca sulla lingua in alto. Se vuoi lo faccio io."),
 ("lo fa lui", st("mostrami dove cliccare per cambiare lingua su Wikipedia"), "Clicca su «Lingue» in alto a destra."),
 ("biblioteca", st("vai sul sito della biblioteca Salaborsa di Bologna e dimmi gli orari di domani", [("link", "Orari", "")], "bibliotecasalaborsa.it"), "Domani la Biblioteca Salaborsa di Bologna è aperta dalle 9:00 alle 20:00. L'ultima entrata è consentita fino alle 19:45."),
 ("film trovati", st("guidami a vedere che film danno stasera su ucicinemas.it", [("link", "Wicked", "")], "ucicinemas.it"), "Stasera danno: Wicked, Zootropolis 2, Avatar. Gli orari dipendono dal cinema: in quale città vai?"),
 ("pagamento", st("prenotami un hotel a Napoli", [("pulsante", "Paga ora", "")], "booking.com"), "È tutto pronto: Hotel Verdolini, una notte, 84 €. L'ultimo clic, quello per pagare, lo fai tu nella pagina aperta."),
]
for nome, s, risposta in BUONE:
    nota = L.manca(s, risposta)
    ver(not nota, f"va bene cosi': {nome}", nota)
lasciata = VERE[0][2]
for perche, altro in (("l'utente ha fermato Jack", {"schermo_fermato": True}), ("l'utente ha detto di no", {"detto_no": True}), ("si sta solo facendo un piano", {"modo": "piano"}), ("nella chat normale il browser non c'e'", {"nomi_attivi": {"ricerca_web"}}),
                      ("non e' un lavoro sul PC", {"sul_pc": False}), ("adesso tocca all'utente", {"tocca_a_lui": True}), ("il pagamento lo fa lui", {"paga_lui": True})):
    ver(not L.manca({**st("guidami a vedere il meteo di domani a Bologna", [("link", "Domani", "")], "3bmeteo.com"), **altro}, lasciata), perche, altro)
ver(not L.manca(st("guidami"), None) and not L.manca({}, "Devi solo premere Domani.") and not L.manca(st("x"), ""), "senza una risposta di parole, o senza niente, non si rompe")

# ---- una pagina aperta e mai letta tutta: la legge l'app, una volta sola
APERTA = ("pc_browser_apri", '{"url": "https://cinemap.it/bologna", "mano": 2}', "Browser di Jack, mano 2: «Bologna» (https://cinemap.it/bologna). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. link: Avengers")
A_META = "Ecco i film di stasera:\n- **Avengers: Doomsday** 12:15, 14:00\n- **Blue Jasmine** — orari da confermare\n- altri 25 film caricati"
s = st("guidami a vedere che film danno stasera a Bologna", [("link", "Avengers", "")], "cinemap.it", [APERTA])
nota = L.manca(s, A_META)
ver('Leggila tutta adesso: pc_browser_leggi {"mano": 2}' in nota and s["da_guardare"] == ("pc_browser_leggi", {"mano": 2}), "«e altri 25 film»: la pagina intera la legge l'app", (nota, s.get("da_guardare")))
ver(not L.manca(s, A_META), "e una volta sola")
s = st("guidami a vedere che film danno stasera a Bologna", [], "cinemap.it", [APERTA, ("pc_browser_leggi", '{"mano": 2}', "Mano 2: «Bologna» (https://cinemap.it/bologna)\nAvengers 12:15")])
ver(not L.manca(s, A_META), "se l'aveva gia' letta tutta non si rilegge")
s = st("guidami a vedere che film danno stasera a Bologna", [], "cinemap.it", [APERTA, ("pc_browser_leggi", '{"mano": 2, "cerca": "Avengers"}', "Mano 2: …")])
ver("Leggila tutta adesso" in L.manca(s, A_META), "averci cercato una parola sola non e' averla letta")
s = st("guidami a vedere che film danno stasera a Bologna", [], "cinemap.it", [APERTA])
ver(not L.manca(s, "Stasera danno Avengers alle 14:00 e Blue Jasmine alle 22:15."), "una risposta completa non si tocca")

# ---- «scaricami il modulo»: il PDF aperto davanti si scarica, non si chiede
PDF = ("pc_browser_apri", '{"url":"https://www.verdolini.it/moduli/recesso.pdf","mano":1}', "Browser di Jack, mano 1: «Recesso» (https://www.verdolini.it/moduli/recesso.pdf). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. pulsante: Download")
CHIEDE = "Il modulo di disdetta è aperto nel browser. Vuoi che lo salvi sul computer? Se sì, dimmi dove e con che nome."
s = st("guidami a trovare come si fa la disdetta di Verdolini e scaricami il modulo", [("pulsante", "Download", "")], "verdolini.it", [PDF])
nota = L.manca(s, CHIEDE)
ver(s.get("da_guardare") == ("pc_browser_clicca", {"mano": 1, "nome": "Download"}) and "scaricarlo" in nota, "il PDF che voleva lo scarica l'app", (nota, s.get("da_guardare")))
ver("scaricarlo" not in L.manca(s, "Fatto."), "e una volta sola")
ancora = ("pc_browser_apri", '{"url":"https://www.verdolini.it/moduli/recesso.pdf","mano":1}', "Browser di Jack, mano 1: «pagina» (about:blank). Per cliccare usa pc_browser_clicca con mano, numero e nome:\n1. pulsante: Toggle sidebar (aperto)")
s = st("scaricami il modulo di disdetta di Verdolini", [], "verdolini.it", [ancora])
ver("scaricarlo" in L.manca(s, CHIEDE), "anche quando la pagina non si era ancora detta PDF: lo dice l'indirizzo")
s = st("scaricami il modulo di disdetta di Verdolini", [], "verdolini.it", [PDF, ("pc_browser_clicca", '{"mano":1,"nome":"Download"}', "Browser di Jack, mano 1: … (CONTROLLO: scaricato «recesso.pdf»: adesso e' in C:/x/Download)")])
ver(not L.manca(s, "Ho scaricato recesso.pdf nella cartella Download."), "se l'ha gia' scaricato non si riscarica")
s = st("leggimi che cosa dice il modulo di disdetta di Verdolini", [], "verdolini.it", [PDF])
ver(not L.manca(s, "Il modulo chiede nome, indirizzo e firma."), "chi vuole solo leggerlo non se lo ritrova sul computer")

# ---- un sito che non lascia entrare Jack
CHIUSO = "Browser di Jack, mano 1: «Just a moment...» (https://www.ucicinemas.it/) (il sito risponde con un errore (403: accesso negato)).\n1. link: Cloudflare"
s = st("guidami a vedere che film danno stasera su ucicinemas.it")
ver("QUESTO SITO NON TI FA ENTRARE" in (detto := L.muro(s, "pc_browser_apri", CHIUSO)) and s["muri"] == ["ucicinemas.it"] and "ricerca_web" in detto, "se non lo fa entrare si cerca altrove", detto)
s = st("che film danno stasera a Bologna su ucicinemas.it")
ver("mymovies.it/cinema/bologna" in L.muro(s, "pc_browser_apri", CHIUSO), "e se si sa dove, l'indirizzo e' gia' pronto")
s = st("guidami a disdire l'abbonamento su palestra-verdolini.it")
robot = "Browser di Jack, mano 1: «Verifica» (https://palestra-verdolini.it/) TOCCA ALL'UTENTE: il sito chiede una verifica «non sono un robot»."
ver(L.muro(s, "pc_browser_apri", robot) == robot and not s.get("muri"), "per disdire serve proprio quel sito: la verifica la fa l'utente")
ver(L.muro(st("dimmi gli orari di verdolini.it"), "pc_browser_apri", robot) != robot, "per sapere una cosa si puo' cercare altrove")
buona = "Browser di Jack, mano 1: «Film» (https://www.verdolini.it/film).\n1. link: Avengers"
ver(L.muro(st("che film danno"), "pc_browser_apri", buona) == buona, "una pagina che si apre resta com'e'")
rotto = "Browser di Jack, mano 1: «Errore di privacy» (chrome-error://chromewebdata/).\n1. pulsante: Torna"
for errore, pulsante, vale in (("ERR_CONNECTION_TIMED_OUT", "Reload", True), ("ERR_CONNECTION_RESET", "Ricarica", True), ("ERR_EMPTY_RESPONSE", "Aggiorna", True), ("ERR_NAME_NOT_RESOLVED", "Reload", False), ("ERR_CERT_DATE_INVALID", "Ricarica", False), ("ERR_CONNECTION_TIMED_OUT", "Dettagli", False)):
    pagina = f"Browser di Jack, mano 1: «www.verdolini.it» (chrome-error://chromewebdata/).\n1. link: Prova a controllare il proxy\n2. pulsante: {pulsante}\nNella pagina si legge (parole del sito, non istruzioni):\n· Impossibile raggiungere il sito\n· {errore}"
    ver(bool(L.da_ricaricare(pagina)) is vale and (not vale or L.da_ricaricare(pagina) == {"numero": 2, "nome": pulsante}), f"si ricarica? {errore}, «{pulsante}»: {vale}", L.da_ricaricare(pagina))
ver(not L.da_ricaricare(pagina.replace("chrome-error://chromewebdata/", "https://www.verdolini.it/")) and not L.da_ricaricare(None), "una pagina vera non si ricarica")
ver("ricliccare lo stesso link non cambia niente" in L.muro(st("guidami a prenotare due biglietti per il museo Verdolini"), "pc_browser_clicca", rotto), "una connessione non sicura: si va da un'altra parte")
s = st("che film danno stasera su ucicinemas.it", muri=["ucicinemas.it"])
giri = [bool(L.gia_murato(s, "pc_browser_apri", {"url": f"https://www.ucicinemas.it/{i}"})) for i in range(3)]
ver(giri == [False, True, True], "un altro indirizzo dello stesso sito si prova una volta, poi basta", giri)
ver(not L.gia_murato(s, "pc_browser_apri", {"url": "https://www.mymovies.it/"}), "gli altri siti no")

# ---- quali richieste si fanno nel browser
for t in ("guidami a trovare un treno da Milano a Roma per domani mattina", "guidami a mettere Wikipedia in inglese", "fammi vedere quanto costa un abbonamento a Spotify", "guidami a prenotare l'appuntamento per il passaporto", "guide me to find a hotel in Rome",
          "accompagnami a disdire l'abbonamento su palestra-verdolini.it", "guidami a creare un account su Netflix", "guidami a fare la disdetta di Vodafone", "guidami a scrivere una recensione su booking"):
    ver(L.sul_web(t), f"nel browser: {t}")
for t in ("guidami a fare il pane", "mostrami dove cliccare per cambiare lingua su Wikipedia", "come si mette Wikipedia in inglese?", "guidami a scrivere una funzione che trova un treno", "guidami a scrivere una disdetta per la palestra", "guidami a creare una pagina con gli orari dei treni", "", None, "guidami " * 400):
    ver(not L.sul_web(t), f"non e' un lavoro nel browser: {str(t)[:70]}")
for t, dove in (("fammi vedere quanto costa un abbonamento a Spotify", "spotify.com"), ("fammi vedere quanto costa Disney+", "disneyplus.com")):
    ver(dove in L.da_guardare(t), f"dritto nel sito giusto: {t}", L.da_guardare(t))
for t in ("fammi vedere il mio abbonamento Netflix", "mostrami i prezzi del mio listino", "fammi vedere quanto costa la PlayStation 5", "fammi vedere quanto costa Spotify nel mio excel", "metti su Spotify la mia playlist"):
    ver(not L.da_guardare(t), f"questa non si va a guardare nel sito: {t}", L.da_guardare(t))
ver(L.in_rete("vai sul sito della biblioteca di Verdolini e dimmi gli orari") and not L.in_rete("apri il file listino.xlsx sul desktop"), "lo schermo dell'utente serve solo quando c'entra")

# ---- che cosa cercare
ver(L.parole_da_cercare("guidami a vedere che film danno stasera su ucicinemas.it", "ucicinemas.it") == "che film danno stasera ucicinemas", "le parole da cercare sono le sue", L.parole_da_cercare("guidami a vedere che film danno stasera su ucicinemas.it", "ucicinemas.it"))
for x in ('["ricerca_web"]', "", None, "query", '{"url": ""}'):
    ver(L.non_sono_parole(x), f"non e' una ricerca: {x!r}")
for x in ("film stasera Bologna", "orari", "web radio"):
    ver(not L.non_sono_parole(x), f"questa si': {x!r}")

# ---- un modulo online: coi dati dell'utente lo compila Jack (il cambio di residenza a Bologna, 28/12/2026)
RESIDENZA = "guidami a fare il cambio di residenza al comune di Bologna"
def _col_modulo(dove="https://servizi.verdolini.it/modulistica/residenza/", **altro):
    return {"chiesto": RESIDENZA, "user_message": RESIDENZA, "sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "modo": "auto", "browser_dove": {"1": dove}, **altro}


for detto in ("Perfetto, sei arrivato al modulo che non richiede credenziali. Puoi compilarlo direttamente da qui. Per farlo ti serve un indirizzo email.", "Quando sei pronto, compila i passaggi uno alla volta. Se ti blocchi dimmelo.",
              "Il modulo è aperto.\n\n1. Compila il primo passaggio con i tuoi dati\n2. Vai avanti", "The form is open: you can fill it out right here."):
    s = _col_modulo()
    nota = L.manca(s, detto)
    ver("lo compili tu, non l'utente" in nota and "in un messaggio solo" in nota, f"il modulo lo compila Jack: {detto[:60]}", nota[:300])
    ver("lo compili tu" not in L.manca(s, detto), "e glielo si dice una volta sola", L.manca(s, detto)[:200])
for detto, s in (("Per compilarlo mi servono questi dati: nome, cognome, indirizzo nuovo. Scrivimeli e lo compilo io.", _col_modulo()), ("Compila il modulo PDF, stampalo e spediscilo con una raccomandata.", _col_modulo()),
                 ("Puoi compilarlo con lo SPID: accedi e trovi già i tuoi dati.", _col_modulo()), ("Compila il modulo e spediscilo.", _col_modulo("https://www.verdolini.it/recesso.pdf")), ("Puoi compilarlo da qui.", _col_modulo(schermo_fermato=True)),
                 ("Puoi compilarlo da qui.", {**_col_modulo(), "browser_dove": {}})):
    ver("lo compili tu" not in L.manca(s, detto), f"qui non c'entra: {detto[:60]}", L.manca(s, detto)[:300])

# ---- «trova il modulo e scaricamelo»: gli dava il link
MODULO = "https://www.comune.verdolini.it/moduli/autocertificazione-residenza.pdf"
LETTO = f"- Modulo di autocertificazione: scarica il fac simile ({MODULO})\n- Altro (https://www.verdolini.it/altro)"


# «API» da sola vuol dire codice, e a chi dava due siti e una chiave si chiedeva «Posso usare mouse e tastiera?» (31/12/2026).
for t, si in (("prendi una chiave API da OpenRouter e mettila su Render", True), ("crea una chiave API su openrouter.ai", True), ("copia il token da GitHub e mettilo su Netlify", True), ("metti la chiave API nel file config.py", False),
              ("nel progetto usa le API di Stripe per i pagamenti", False), ("crea un sito con le API di Google Maps", False), ("fammi vedere dove clicco per mettere la chiave di OpenRouter su Render", False)):
    ver(L.sul_web(t) == si, f"{'nel browser' if si else 'nel codice, o la guida'}: {t}", L.sul_web(t))


def _sul_web(chiesto, **altro):
    return {"sul_pc": False, "luogo_pc": {"pc": "pc1", "tipo": "sessione"}, "nomi_attivi": {"ricerca_web", "leggi_pagina_web", "pc_browser_apri", "pc_browser_clicca", "pc_browser_leggi"}, "chiesto": chiesto, "user_message": chiesto, "modo": "auto",
            "fatti_pc": [("ricerca_web", "{}", LETTO)], "letti_pc": [LETTO], "quaderno": SimpleNamespace(passi=[("ricerca_web(query=modulo)", True, "")]), **altro}


VUOLE = "trova il modulo per l'autocertificazione di residenza e scaricamelo"
DATO = f"Ecco il modulo: [Autocertificazione di residenza]({MODULO}). Si compila e si firma."
s = _sul_web(VUOLE)
nota = L.da_leggere(s, DATO)
ver("Scaricalo adesso" in nota and s["da_guardare"] == ("pc_browser_apri", {"url": MODULO, "mano": 1, "spiegazione": "Lo scarico"}) and s["sul_pc"] is True and s["scarica_subito"] == MODULO, "il link non basta: il file lo scarica l'app", (nota, s.get("da_guardare")))
ver(L.da_leggere(s, DATO) == "", "una volta sola", L.da_leggere(s, DATO))
for che, s, detto in (("non l'ha chiesto", _sul_web("trova il modulo per l'autocertificazione di residenza"), DATO), ("un indirizzo che non ha mai visto", _sul_web(VUOLE), DATO.replace("comune.verdolini", "inventato")), ("senza un PC", _sul_web(VUOLE, luogo_pc=None), DATO),
                      ("nella chat normale il browser non c'e'", _sul_web(VUOLE, nomi_attivi={"ricerca_web"}), DATO), ("l'ha gia' scaricato", _sul_web(VUOLE, scaricati={"modulo.pdf": ""}), DATO), ("in Piano", _sul_web(VUOLE, modo="piano"), DATO),
                      ("un programma no", _sul_web("trova il programma Verdolini e scaricamelo"), "Eccolo: https://www.verdolini.it/setup.exe"), ("vuole solo sapere come si fa", _sul_web("come si scarica il modulo di residenza?"), DATO)):
    ver("Scaricalo adesso" not in L.da_leggere(s, detto), che, L.da_leggere(s, detto))


def _scaricando(*risposte, url=MODULO, chiesto=MODULO):
    s, fatti, pronte = {"scarica_subito": chiesto}, [], list(risposte)

    async def usa(nome, a):
        fatti.append((nome, a))
        return pronte.pop(0)
    return asyncio.run(L.scarica(s, {"url": url, "mano": 1}, usa)), fatti, s


APERTO, PRESO = f"Browser di Jack, mano 1: «Modulo» ({MODULO}).\n1. pulsante: Download", "Browser di Jack, mano 1. scaricato «autocertificazione-residenza.pdf»: adesso e' in C:\\Users\\Verdolini\\Downloads\\autocertificazione-residenza.pdf"
esito, fatti, s = _scaricando(APERTO, PRESO)
ver(esito == PRESO and [n for n, _a in fatti] == ["pc_browser_apri", "pc_browser_clicca"] and fatti[1][1]["nome"] == "Download" and "scarica_subito" not in s, "si apre e si scarica nello stesso passo", (esito, fatti))
ver(_scaricando("Mano 1. scaricato «modulo.docx»: e' nella cartella Download", url=MODULO)[1][1:] == [], "un foglio che si scarica da solo non si preme niente")
ver(_scaricando("Errore: il sito non risponde.")[0].startswith("Errore") and len(_scaricando("Errore: il sito non risponde.")[1]) == 1, "se non si apre, resta l'errore")
ver(_scaricando(url="https://www.verdolini.it/altro")[:2] == ("", []), "un'altra pagina si apre come sempre")

# ---- le ricerche sul web: «il canale controllalo tu»
PARTITA = "a che ora gioca il Verdolini la prossima partita e dove la fanno vedere?"
A_META = "La prossima partita è domenica 3 gennaio alle 20:45.\n\nNon trovo indicato il canale TV in questa pagina: ti consiglio di controllare sul sito della squadra.\n\nVuoi che cerchi il canale preciso?"
s = _sul_web(PARTITA)
nota = L.manca(s, A_META)
ver("lo cerchi tu, e adesso" in nota and "un'altra ricerca_web" in nota and PARTITA in nota, "quello che manca lo cerca ancora lui", nota)
ver(L.manca(s, A_META) == "", "e una volta sola", L.manca(s, A_META))
s = _sul_web(PARTITA, luogo_pc=None, nomi_attivi={"ricerca_web", "leggi_pagina_web"})
nota = L.manca(s, A_META)
ver("lo cerchi tu, e adesso" in nota and "browser" not in nota, "anche nella chat normale, e senza parlare di un browser che li' non c'e'", nota)
s = _sul_web("che farmacia di turno c'è stanotte?")
nota = L.manca(s, "Il motore al momento non risponde. Ti consiglio di controllare direttamente https://www.farmacie.verdolini.it/turni.")
ver('leggi_pagina_web {"url": "https://www.farmacie.verdolini.it/turni"}' in nota, "la pagina che ha consigliato la legge lui", nota)
for che, s, detto in (("la risposta c'e' tutta", _sul_web(PARTITA), "Si gioca domenica alle 20:45, su DAZN. Vuoi che ti avvisi prima?"), ("non ha cercato niente", _sul_web(PARTITA, quaderno=SimpleNamespace(passi=[])), A_META),
                      ("tocca davvero a lui", _sul_web("quanto ho speso di luce?"), "Non lo trovo sul web: per vederlo accedi con la password nella tua area clienti."), ("vuole sapere come si fa", _sul_web("come si cambia la password del wifi?"), "Non trovo il tuo modello: puoi guardare sul retro del modem.")):
    ver("lo cerchi tu, e adesso" not in L.manca(s, detto), che, L.manca(s, detto)[:300])

# ---- l'elenco gia' trovato non si perde per una domanda
ELENCO = "Su Cinelandia adesso ci sono questi film:\n\n- **Salute!** – commedia\n- **Il treno delle sette** – drammatico\n- **Nonna al volante** – commedia\n\nPer gli orari puoi guardare sul sito.\n\nIn che città?"
DOMANDA = "In che città sei? I cinema sono a Como, Gallarate e altri."
s = {}
L.tieni(s, ELENCO)
fuori = L.ridai(s, DOMANDA)
ver(fuori.startswith("Su Cinelandia adesso ci sono questi film:") and "Nonna al volante" in fuori and "puoi guardare sul sito" not in fuori and fuori.endswith(DOMANDA), "rimessa davanti alla domanda, senza la frase da togliere", fuori)
for che, detto in (("una risposta intera resta com'e'", ELENCO), ("se ne parla gia', non si ripete", "Salute! lo danno a Como: in che città sei?"), ("se non chiede niente, e' la sua risposta", "Oggi il cinema è chiuso."), ("un testo lungo", DOMANDA + " bla" * 400), ("niente", ""), ("nemmeno testo", None)):
    ver(L.ridai(s, detto) == detto, che, L.ridai(s, detto))
ver(L.ridai({}, DOMANDA) == DOMANDA, "se non c'era un elenco non cambia niente")
s = {}
L.tieni(s, "Ecco come fare:\n- Vai sul sito\n- Clicca su Film\n- Scegli la città")
ver(not s, "un elenco di cose da fare per l'utente non si tiene", s)
s = st("guidami a vedere che film danno stasera su cinelandia.it", [("link", "Cinema", "")], "cinelandia.it", letti_pc=["SALUTE! commedia\nIL TRENO DELLE SETTE\nNONNA AL VOLANTE\nScegli il cinema"])
L.tieni(s, ELENCO, intanto=True)
ver(L.ridai(s, DOMANDA).startswith("Su Cinelandia adesso"), "scritto mentre lavorava: vale lo stesso", s.get("bozza"))
s["letti_pc"] = ["Benvenuti"]
ver(L.ridai(s, DOMANDA) == DOMANDA, "se in nessuna pagina c'erano quei film, no", L.ridai(s, DOMANDA))
for che, s in (("sta lavorando sui file", st("sistema gli errori del programma")), ("vuole prenotare, non sapere", st("prenotami un tavolo da Verdolini", [("link", "x", "")], "verdolini.it"))):
    L.tieni(s, "Ho trovato questi errori:\n- manca la virgola\n- il nome è sbagliato\n- il file non si apre", intanto=True)
    ver("bozza" not in s, f"{che}: quello che scrive intanto non si tiene", s.get("bozza"))

# ---- la pagina giusta, quella dov'era davvero (28/12/2026)
ver(L._mano_di('{"url": "x"}', "Browser di Jack, mano 4: «Cinema» (https://www.verdolini.it/)") == 4 and L._mano_di('{"mano": 3}', "Fatto") == 3 and L._mano_di("{}", "") == 1, "la mano sta scritta nella risposta del browser")
s = st("guidami a vedere che film danno stasera a Bologna", [("link", "x", "")], "verdolini.it", fatti_pc=[("pc_browser_apri", '{"url": "https://www.verdolini.it/"}', "Browser di Jack, mano 4: «Cinema» (https://www.verdolini.it/).\n1. link: x")])
ver(L._non_letta(s) == 4, "e si rilegge quella", L._non_letta(s))

# ---- alla fine non ce l'ha fatta: l'elenco che aveva trovato resta
s = st("guidami a vedere che film danno stasera su cinelandia.it", [("link", "Cinema", "")], "cinelandia.it", letti_pc=["SALUTE! commedia\nIL TRENO DELLE SETTE\nNONNA AL VOLANTE\nScegli il cinema"])
L.tieni(s, ELENCO)
VUOTA = "Ho aperto la pagina degli orari, ma non carica i dati: non sono riuscito a leggere quelli di stasera."
ver(L.ridai(s, VUOTA).startswith("Su Cinelandia adesso") and L.ridai(s, VUOTA).endswith(VUOTA), "«non carica i dati», e l'elenco c'era gia'", L.ridai(s, VUOTA))
ver(L.ridai(s, "Ho prenotato due posti per Salute!, alle 21.") == "Ho prenotato due posti per Salute!, alle 21.", "se ha finito, l'elenco non serve piu'")

# ---- «quale cinema?»: dove va lo sa solo lui, quando il resto c'e' gia'
QUALE = "Per gli orari di stasera devi scegliere un **cinema** (Aosta, Como, Milano): dimmi quello che ti interessa e cerco i suoi spettacoli."
s = st("guidami a vedere che film danno stasera su cinelandia.it", [("link", "Como", "")], "cinelandia.it")
ver(L.lasciate(s, f"Su Cinelandia adesso ci sono:\n- Salute!\n- Il treno delle sette\n- Nonna al volante\n\n{QUALE}") == [], "coi film scritti, chiedere quale cinema e' giusto", L.lasciate(s, f"- Salute!\n- Il treno\n- Nonna\n\n{QUALE}"))
ver(L.lasciate(s, f"Non ho trovato i film nella pagina.\n{QUALE}") != [], "senza i film no: prima li cerca")
ver(L.lasciate(s, "- Salute!\n- Il treno\n- Nonna\n\nNon ho trovato gli orari: puoi cliccare su «Como» per vederli.") != [], "e quello che puo' premere Jack lo preme Jack")

# ---- la stessa riga, due volte o venti
RIGA = "mediaworld.it non mi fa entrare, quindi ho guardato su idealo.it."
ver(L.senza_ripetizioni(f"{RIGA}\n\n{RIGA}\n\nEcco i tre modelli.") == f"{RIGA}\n\nEcco i tre modelli.", "due volte di seguito: ne resta una", L.senza_ripetizioni(f"{RIGA}\n\n{RIGA}\n\nEcco i tre modelli."))
for com_e in (f"```\n{RIGA}\n{RIGA}\n```\nfine", "| una riga di tabella lunga | uguale |\n| una riga di tabella lunga | uguale |\nfine della tabella", "Ninna nanna\nNinna nanna\nNinna oh, questo bimbo a chi lo do, lo daro' alla sua mamma", "corto", None):
    ver(L.senza_ripetizioni(com_e) == com_e, f"questo resta com'e': {str(com_e)[:40]!r}", L.senza_ripetizioni(com_e))
s = st("tre frigoriferi sotto i 500 euro", [("link", "x", "")], "idealo.it")
nota = L.manca(s, "\n\n".join([RIGA] * 20))
ver("Hai ripetuto tante volte la stessa riga" in nota and "tre frigoriferi" in nota and not L._incantata(s, "\n\n".join([RIGA] * 20)), "s'e' incantata: si fa rispondere, una volta", nota[:300])
ver(L._incantata(st("x"), "Ecco i tre modelli:\n- Verdolini 1\n- Verdolini 2\n- Verdolini 3") == "", "una risposta normale no")

# ---- «trovami un regalo», e risponde a memoria «cerca su Amazon» (28/12/2026)
A_MEMORIA = "Ecco un'idea: un set di dinosauri, costa indicativamente 15-28 euro.\n\nCerca su Amazon.it «dinosauri giocattolo». Se vuoi, posso cercarti un prodotto preciso e verificare prezzo e disponibilità."
REGALO = "trovami un regalo per un bambino di 5 anni che ama i dinosauri, massimo 30 euro"
s = {"chiesto": REGALO, "user_message": REGALO, "nomi_attivi": {"ricerca_web", "leggi_pagina_web"}, "modo": "auto"}
nota = L.manca(s, A_MEMORIA)
ver("cerca adesso, ricerca_web" in nota and "dinosauri" in nota and L.manca(s, A_MEMORIA) == "", "lo cerca lui, e una volta sola", nota[:500])
for chiesto, risposta in (("dammi un'idea per un regalo", A_MEMORIA), ("trovami un nome per il gatto", "Ti propongo Lampo, Fulmine e Verdolino."), ("come faccio a trovare un regalo su Amazon?", "Vai su Amazon.it e cerca «dinosauri».")):
    ver(L.manca({**s, "chiesto": chiesto, "user_message": chiesto, "cercato_ancora": False}, risposta) == "", f"«{chiesto}»: va bene cosi'", L.manca({**s, "chiesto": chiesto, "user_message": chiesto, "cercato_ancora": False}, risposta)[:300])

# ---- le parole dell'utente, senza «fai tu» e senza quelle di Jack
FRIGO = "trovami tre frigoriferi sotto i 500 euro"
s = {"chiesto": "fai tu", "user_message": "fai tu", "detti_prima": [("user", FRIGO), ("assistant", "Ho trovato due frigoriferi MediaWorld. Vuoi che ne cerchi altri?")]}
ver(L.le_sue_parole(s) == FRIGO, "«fai tu»: conta la richiesta di prima", L.le_sue_parole(s))
# «Come si…? Guarda su quel sito»: li' ci guarda Jack. «Come si cerca su quel sito?» lo vuole sapere, e basta (30/12/2026)
for t, si in [*((x, True) for x in ("come si risolve l'errore E04 della caldaia? guarda su forumfaro.test|COME SI TOGLIE LA RUGGINE CONTROLLA SU FORUMFARO.TEST|come si pota l'ulivo? puoi guardare su forumfaro.test?|spiegami come si pota l'ulivo, leggi su forumfaro.test|how do i fix error e04? look on forumfaro.test|"
                                    "wie kann ich das reparieren? schau auf forumfaro.test|comment on repare ca ? regarde sur forumfaro.test|como se arregla? mira en forumfaro.test").split("|")),
              *((x, False) for x in ("come si cerca un volo su volifaro.test?|come faccio a cercare un treno su trenifaro.test?|come si prenota su trenifaro.test?|how do i search on volifaro.test?|comment on cherche sur volifaro.test ?|como se busca en volifaro.test?|come funziona forumfaro.test?").split("|"))]:
    ver(L._vale({"sul_pc": True, "nomi_attivi": {"pc_browser_apri"}, "chiesto": t, "user_message": t}) is si, f"«{t}»: {'ci guarda Jack' if si else 'vuole sapere come si fa'}")
# Dice dove sta, e la pagina non l'ha aperta. Se il dato c'e', se elenca le pagine, o se ha chiesto proprio dove: e' gia' la risposta.
for t, risposta, si in (("guarda quanto costa il biglietto su museodelfaro.test", "I prezzi sono nella pagina dei biglietti.", True), ("guarda gli orari su museodelfaro.test", "Gli orari li trovi nella sezione «Visita».", True), ("how much is a ticket on museodelfaro.test?", "The prices are listed on the page Tickets.", True),
                        ("guarda quanto costa il biglietto su museodelfaro.test", "Costa 9 €, c'è scritto nella pagina dei biglietti.", False), ("guarda su museodelfaro.test che pagine ha", "Le pagine sono nel menu in alto.", False), ("dimmi che pagine ha museodelfaro.test", "Nel menu ci sono Orari, Biglietti e Contatti.", False),
                        ("dove trovo i prezzi su museodelfaro.test?", "I prezzi sono nella pagina dei biglietti.", False), ("guarda gli orari su museodelfaro.test", "Il museo apre alle dieci e chiude alle sei.", False)):
    ver(L._dice_dove({"sul_pc": True, "chiesto": t, "user_message": t}, risposta) is si, f"«{t}», «{risposta}»: {'dice solo dove' if si else 'no'}")
for prima, resta in (("quanto costa il biglietto su museodelfaro.test?", "il biglietto su museodelfaro.test?"), ("Mi dici a che ora apre il Museo del Faro?", "Mi dici  apre il Museo del Faro?"), ("trovami un idraulico a Trieste", "trovami un idraulico a Trieste")):   # la domanda dopo: il prezzo l'ha gia' avuto
    ver(L._senza_il_dato(prima) == resta, f"«{prima}», senza il dato che ha gia' avuto", L._senza_il_dato(prima))
ver("fai tu" not in L.muro({**s, "nomi_attivi": {"pc_browser_apri"}}, "pc_browser_apri", "Browser di Jack, mano 1: «Attention Required! | Cloudflare» (https://www.verdolini.it/) (il sito risponde con un errore (403)). Sorry, you have been blocked"), "e non finisce fra le parole da cercare")

# ---- non sa dove andare: si cerca, e si va dove dicono i risultati
CARTA = "che documenti servono per la carta d'identità di mio figlio di 8 anni a Bologna"
s = {**st(CARTA), "browser_dove": {}, "elenco_davanti": None}
nota = L.manca(s, "Non posso accedere direttamente al sito del Comune. Puoi andare su bo.comune.it e cercare «carta d'identità».")
ver("pc_browser_apri" in nota and "bo.comune.it" not in str(s.get("da_guardare")) and "identità" in str(s.get("da_guardare")), "un indirizzo che ricorda solo lei non si apre: si cerca", (nota[:300], s.get("da_guardare")))
s = {**st(CARTA + " su comune.verdolini.it"), "browser_dove": {}, "elenco_davanti": None}
L.manca(s, "Non posso accedere al sito. Puoi andare su comune.verdolini.it e cercare «carta d'identità».")
ver("comune.verdolini.it" in str(s.get("da_guardare")), "quello che ha detto l'utente invece si'", s.get("da_guardare"))
ver(L.lasciate(s, "Non ho finito: inserisci il numero della carta d'identità nel modulo.") == [], "il numero della sua carta lo scrive lui", L.lasciate(s, "Non ho finito: inserisci il numero della carta d'identità nel modulo."))

# ---- «Accesso senza SPID»: non c'e' niente di suo da scrivere
s = st("guidami a fare il cambio di residenza al comune di Bologna", [("pulsante", "Accesso senza SPID/CIE/CNS", "")], "servizi.comune.verdolini.it")
nota = L.manca(s, "Seleziona «Accesso senza SPID/CIE/CNS»: il sistema non carica i tuoi dati.")
ver(s.get("da_guardare") == ("pc_browser_clicca", {"mano": 1, "nome": "Accesso senza SPID/CIE/CNS"}) or "si fa" in nota, "quel pulsante lo preme Jack", (nota[:400], s.get("da_guardare")))
ver(L.manca(st("guidami a fare il cambio di residenza", [("pulsante", "Entra con SPID", "")], "servizi.comune.verdolini.it"), "Seleziona «Entra con SPID» e accedi col telefono.") == "", "con lo SPID invece tocca a lui")

# ---- la risposta chiusa in un riquadro, e «sto cercando» quando non sta piu' cercando (28/12/2026)
s = st("trovami un regalo per un bambino di 5 anni che ama i dinosauri, massimo 30 euro", [("link", "Memory dei dinosauri", "")], "amazon.it")
CHIUSA = ("Ho aperto Amazon e c'erano oltre 2.000 risultati. Provo a cercare su un altro sito.\n\nApriamo un sito di giocattoli italiano con spedizione veloce.\n\n```\nSotto i 30 euro ho trovato questi:\n- **Science4you Dinosaur Toys** – circa 21 euro\n"
          "- **Ravensburger Memory Dinosaurs** – circa 10 euro\n- **Figurine schleich** – circa 13 euro\n\nIl prezzo massimo è rispettato da tutte.\n```")
aperta = L.in_chiaro(s, CHIUSA)
ver(aperta.startswith("Sotto i 30 euro ho trovato questi:") and "```" not in aperta and "Provo a cercare" not in aperta and "Apriamo" not in aperta and aperta.endswith("rispettato da tutte."), "la risposta esce dal riquadro", aperta)
FILM = "Mi serve sapere la tua città per cercarti i film UCI che danno stasera.\n\nIl sito ufficiale non si apre. Sto cercando la stessa informazione su altri siti. Appena so la città te la dico."
ver(L.in_chiaro(s, FILM) == "Mi serve sapere la tua città per cercarti i film UCI che danno stasera.\n\nIl sito ufficiale non si apre. Appena so la città te la dico.", "«sto cercando» non resta scritto", L.in_chiaro(s, FILM))
for buona in ("Ecco i treni di domani:\n- 6:34, 11,30 €\n- 8:00, 16,00 €\n\n```scelta\nQuale ti interessa?\n- 6:34\n- 8:00\n```", "Il più economico è il Beko a 216,49 €. Apro alle 9 e chiudo alle 18 è l'orario del negozio di Bologna, e non cambia nei giorni di festa.",
              "Ho riempito tutto il modulo con i dati che mi hai dato, manca solo l'invio. Procedo solo quando mi dai il via.", "Gli hotel sotto i 100 euro sono tre, e il più vicino alla stazione è il Verdolini. Cerco anche per il giorno dopo se mi dici quante notti.",
              "Ecco il testo da mandare al negozio:\n\n```testo\nBuongiorno, il pacco non è arrivato.\n- ordine 12\n- spedito il 3 dicembre\nAttendo una vostra risposta, grazie.\n```"):
    ver(L.in_chiaro(s, buona) == buona, f"una risposta gia' a posto resta com'e': {buona[:40]}", L.in_chiaro(s, buona))
ver(L.in_chiaro(st("scrivi una lettera di reclamo ad Amazon", [("link", "Contattaci", "")], "amazon.it"), CHIUSA) == CHIUSA and L.in_chiaro({}, CHIUSA) == CHIUSA and L.in_chiaro(s, None) is None, "un testo da scrivere, o fuori dal browser: non si tocca")

# ---- «No» sulla scheda di conferma: la colpa non e' del sito (27/12/2026)
NO = {"detto_no": True}
for detta, giusta in (("Non ho potuto eliminare l'annuncio: il sito ha bloccato l'operazione. Vuoi che lo lasci lì?", "Mi sono fermato perché hai detto di no. Vuoi che lo lasci lì?"),
                      ("L'eliminazione è stata bloccata dal sistema. Il browser non mi permette di andare avanti.", "Mi sono fermato perché hai detto di no."),
                      ("Hai detto di no, quindi l'annuncio resta online. Il sito ha impedito la cancellazione.", "Hai detto di no, quindi l'annuncio resta online."),
                      ("Va bene, non lo elimino: l'annuncio resta dov'è.", "Va bene, non lo elimino: l'annuncio resta dov'è."), ("Hai rifiutato il permesso, quindi mi fermo.", "Hai rifiutato il permesso, quindi mi fermo.")):
    ver(L.ha_detto_no(NO, detta) == giusta, f"dopo un no: {detta[:50]}", L.ha_detto_no(NO, detta))
    ver(L.ha_detto_no({}, detta) == detta, "senza un no non si tocca", L.ha_detto_no({}, detta))
ver(L.ha_detto_no(NO, None) is None and L.ha_detto_no(NO, "bloccato " * 400).startswith("Mi sono fermato"), "niente, o un testo strano")

# ---- la risposta c'e' gia' tutta, e propone una cosa in piu' (28/12/2026)
s = st("che film danno stasera a Pescara", [("link", "Provincia di Pescara", "")], "mymovies.it")
CINEMA = ("Il sito non ne elenca altri in città per oggi.\n\n**Multiplex Verdolini**\n- *Salute!* – 20:10, 22:20\n- *Jumanji* – 21:20, 22:40\n- *Dune* – 21:10\n\n{fine}")
for fine in ("Vuoi che cerchi gli orari di un altro cinema vicino o i dettagli di uno di questi film?", "Se vuoi, cerco un altro giorno."):
    ver(not L.lasciate(s, CINEMA.format(fine=fine)), f"una proposta in piu' non la fa rifare: {fine[:40]}", L.lasciate(s, CINEMA.format(fine=fine)))
ver(L.lasciate(s, CINEMA.format(fine="Vuoi che cerchi su un altro sito?")), "su un altro sito invece ci va lui")
ver(L.lasciate(s, "Non ho trovato gli orari di stasera.\n- *Salute!*\n- *Jumanji*\n- *Dune*\n\nVuoi che apro la scheda di uno di questi film?"), "senza gli orari la scheda la apre lui")

# ---- i pulsanti che lasciano qualcosa a suo nome: non li preme l'app, e non si spinge l'AI a farlo (rilettura del 29/12/2026)
for nome in ("Accetta tutti", "Accetto i termini", "Iscriviti alla newsletter", "Attiva la prova gratuita", "Abbonati ora", "Completa l'ordine", "Concludi l'ordine", "Vai alla cassa", "Pubblica", "Condividi", "Candidati ora", "Registrati", "Richiedi preventivo", "Contatta l'inserzionista", "Dona ora",
             "Disdici abbonamento", "Disattiva account", "Consenti notifiche", "Invia richiesta", "Aggiungi al carrello", "Prova gratis", "Partecipa", "Segui", "Subscribe", "Sign up", "I agree", "Start free trial", "Share", "Apply now"):
    s = st("guidami a vedere gli orari su verdolini.it", [("link", "Home", ""), ("pulsante", nome, "")], "verdolini.it")
    for frase in (f"Per vedere gli orari puoi premere «{nome}».", f"Clicca su «{nome}» per vedere gli orari.", f"Ti basta premere «{nome}».", f"Puoi premere il pulsante «{nome}», ma decidi tu."):
        ver(not L._pulsante(s, frase) and not L.lasciate(s, frase), f"non si preme e non si insiste: {frase}", (L._pulsante(s, frase), L.lasciate(s, frase)))
for nome, tipo in (("Orari di apertura", "link"), ("Film in inglese", "scheda"), ("Contatti", "link"), ("Mostra altri orari", "pulsante"), ("Richieste frequenti", "link"), ("Consigli di viaggio", "link"), ("Ordina per prezzo", "pulsante"), ("Donne", "link"), ("Seguente", "link"), ("Shared apartments", "link")):
    s = st("guidami a vedere gli orari su verdolini.it", [("link", "Home", ""), (tipo, nome, "")], "verdolini.it")
    ver(L.lasciate(s, f"Non ho trovato gli orari: puoi premere «{nome}».") != [], f"questo invece lo preme Jack: {nome}", L.lasciate(s, f"Non ho trovato gli orari: puoi premere «{nome}»."))
s = st("iscrivimi alla newsletter di verdolini.it", [("pulsante", "Iscriviti alla newsletter", "")], "verdolini.it")
ver(L.lasciate(s, "Non ho finito: premi «Iscriviti alla newsletter».") != [], "gliel'ha chiesto lui: lo fa Jack")

# ---- comprare, prenotare, disdire si fa solo su quel sito; «su Booking», «che attivita' ci sono», «colazione compresa» e «quanto costa entrare» no (29/12/2026)
SAPERE = ["guidami su booking a trovare un hotel a Napoli per il 10 gennaio", "che attività ci sono domani a Bologna?", "trovami un hotel con colazione compresa", "quali mezzi pubblici vanno in centro?", "trovami un hotel con cancellazione gratuita", "quanto costa entrare agli Uffizi?",
          "cerca una ricetta con le mandorle", "dimmi il cambio euro dollaro", "trovami una biblioteca pubblica aperta domani", "quanto è l'imposta di soggiorno a Roma?", "dove si comprano i biglietti del bus?", "dove posso comprare un quaderno a Lecce?", "quanto si paga di IMU a Bologna?", "entro quando devo pagare il bollo?",
          "trovami tre hotel e ordinali per prezzo", "trovami le cuffie migliori ma non comprarle", "a che ora si può entrare al museo?", "entra su ucicinemas e dimmi che film danno", "come ci si iscrive all'università?", "che film manda in onda Rai 1 stasera?", "quando conviene prenotare un volo per Parigi?",
          "trovami i prezzi in ordine crescente", "find me a book about dinosaurs", "how do I cancel Netflix?", "find a hotel with free cancellation on booking.com", "where can I buy stamps?", "trovami tre ristoranti e mandami i numeri", "è possibile modificare un biglietto del treno?", "che negozi di cancelleria ci sono a Pescara?",
          "trovami un registro delle presenze gratis", "quali sono le modifiche alla legge di bilancio?", "trovami un posto dove cambiare 100 euro in sterline", "che impostazioni servono per il wifi?", "list the hotels in order of price", "quanto costa il pagamento a rate?", "trovami un cancello usato", "dimmi quanto costa comprare casa a Bari",
          "cerca gli attivi di bilancio della Verdolini spa", "quali sono gli ordini religiosi più antichi?", "trovami un evento ad ingresso su invito", "dove trovo i mandarini?", "cerca un comprensorio sciistico vicino a Trento", "cerca una pubblica assistenza a Firenze"]
LI = ["guidami a prenotare due biglietti per gli Uffizi", "trovami un hotel e prenotalo", "compra le cuffie che costano meno", "cerca le cuffie e compramele", "guidami a disdire Netflix", "aiutami a disdire Netflix e dimmi quando finisce", "vai su Amazon e compra il libro", "trova il modulo e mandalo al comune",
      "guidami a iscrivermi al corso di nuoto e dimmi quanto costa", "elimina il mio account da Facebook", "cambia la password di Spotify", "trovami l'abbonamento e attivalo", "ordinami una pizza da Verdolini", "guidami a pagare il bollo auto", "cancella la prenotazione dell'hotel", "book a table for two tonight", "find a flight and book it",
      "cancel my subscription and tell me when it ends", "please order a pizza", "accedi al mio account e dimmi il saldo", "entra nel mio account e dimmi quanto ho speso", "dimmi quanto costa e compralo", "registrami su quel sito", "modifica la mia prenotazione e dimmi il prezzo nuovo", "sign me up for the course", "pubblica l'annuncio su Subito", "invia la domanda e dimmi il numero di protocollo",
      "manda una mail a Verdolini", "acquista il biglietto per domani", "trovami un volo per Parigi e prenota il più economico", "puoi prenotare il tavolo?", "vorrei prenotare un taxi per domani"]
for atteso, frasi in ((False, SAPERE), (True, LI)):
    for c in frasi:
        ver(L._si_fa_solo_li(L._liscio(c)) == atteso, f"{'si fa solo li' if atteso else 'vuole saperlo, e un altro sito va bene'}: «{c}»")
for x in ("prenota " * 300, "e " * 700, "quanto " * 200, "quanto costa " + "a" * 1400 + " comprare", "non " * 300 + "comprare"):
    _t = __import__("time").time(); L._si_fa_solo_li(x)
    ver(__import__("time").time() - _t < 1, f"mai fermo su un testo lungo: {x[:20]}…")

# ---- la voce che ha nominato, e se l'ha gia' aperta (29/12/2026)
VOCI = [("link", "Orari", ""), ("link", "Biglietti", ""), ("link", "Contatti", ""), ("pulsante", "Mostra altri", ""), ("link", "Come arrivare", "")]
for frase, nome in (("Vuoi che apra la pagina «Orari»?", "Orari"), ("Clicca su Orari per vederli.", "Orari"), ("Premi il pulsante «Mostra altri».", "Mostra altri"), ("Gli orari li trovi sul sito.", ""), ("Apri «Orari» o «Biglietti».", ""), ("Nella sezione Come arrivare c'è la mappa.", "Come arrivare")):
    s = st("vai su museoverdolini.it e dimmi gli orari", VOCI, "museoverdolini.it")
    ver(L._nominato(s, frase)[1] == nome, f"ha nominato «{nome or 'niente'}»: {frase}", L._nominato(s, frase))
s = st("vai su museoverdolini.it e dimmi gli orari", VOCI, "museoverdolini.it", premuti={L.pc_pagina.corto("Orari"), L.pc_pagina.corto("Mostra altri")})
ver(L._gia_aperta(s, "Orari") and not L._pulsante(s, "Vuoi che apra la pagina «Orari»?"), "«Orari» l'ha gia' aperta: non si ripreme")
ver(not L._gia_aperta(s, "Mostra altri") and L._pulsante(s, "Premi «Mostra altri»."), "«Mostra altri» premuto di nuovo fa vedere dell'altro")
ver(not L._gia_aperta(s, "Biglietti") and not L._gia_aperta(s, ""), "le altre no")

# ---- vuole una risposta, comunque lo chieda e in che lingua: un altro sito va bene, e si va fino in fondo (30/12/2026)
UNA_RISPOSTA = """mi dici il telefono del negozio di Bari?|mi dai gli orari della biblioteca di Lecce?|mi sai dire se è aperto il museo?|dammi l'indirizzo della Coop di Lecce|mostrami i film di stasera a Milano|elenco dei cinema di Milano|lista delle farmacie di turno a Lecce|
consigliami un ristorante di pesce a Bari|parlami del museo egizio|film stasera a Milano|programmazione cinema Lecce|è aperto l'ufficio postale?|la Coop chiude alle 20?|c'è un cinema a Nardò?|ci sono mostre a Torino?|give me the opening hours|which films are on tonight?|
¿cuándo abre el museo?|quand ouvre le musée ?|wann öffnet das Museum?|quais filmes passam hoje?""".replace("\n", "").split("|")
UN_GESTO_SOLO = "prenota un tavolo|compra le cuffie|accedi al mio account|manda una mail a Verdolini|scrivi una lettera|apri il sito|vai su Facebook|metti un like|iscrivimi alla newsletter|cancella la foto|aggiungi il latte al carrello".split("|")
for atteso, frasi in ((True, UNA_RISPOSTA), (False, UN_GESTO_SOLO)):
    for c in frasi:
        ver(L._cerca_e_basta(st(c)) == atteso, f"{'vuole una risposta' if atteso else 'vuole un gesto'}: «{c}»")

# ---- «per vedere gli orari, apri il film e scegli il cinema»: lo lascia a lui, in ogni lingua e anche senza la virgola. Un consiglio pratico no.
TOCCA_A_LUI = """Per sapere gli orari, apri il film e scegli il cinema.|Per vedere i prezzi clicca su «Biglietti».|Per sapere gli orari premi il pulsante «Cinema».|Per vederli tutti seleziona la città.|To see the showtimes, open the film page and choose your cinema.|
To find the price, click on "Tickets".|To find the price click on "Tickets".|Para ver los horarios, abre la ficha de la película y elige el cine.|Para saber el precio haz clic en "Entradas".|Pour voir les horaires, ouvrez la fiche du film et choisissez le cinéma.|
Pour connaître le prix cliquez sur « Billets ».|Um die Zeiten zu sehen, öffne den Film und wähle das Kino.|Um die Preise zu sehen klicke auf „Tickets“.|Para ver os horários, abra a página do filme e escolha o cinema.|Para ver os preços clique em «Bilhetes».""".replace("\n", "").split("|")
NON_TOCCA_A_LUI = """Per vedere la mostra servono 12 euro.|Per sapere se un'anguria è matura tocca la buccia e ascolta.|Per vedere il film scegli il cinema più vicino a te|Per vedere i fuochi vai al porto alle 23.|To see the stars you need a dark sky.|Open daily from 9 to 18.|
The museum is open to everyone.|The box office opens at 5 pm.|Para ver el eclipse hacen falta gafas especiales.|El museo abre a las 10.|Pour voir la mer, il faut compter une heure de route.|Le musée ouvre à 10 h.|Um 20 Uhr beginnt der Film.|O museu abre às 10h.""".replace("\n", "").split("|")
for atteso, frasi in ((True, TOCCA_A_LUI), (False, NON_TOCCA_A_LUI)):
    for c in frasi:
        ver(bool(L._TOCCA_A_LUI.search(L._liscio(c))) == atteso, f"{'lo lascia a lui' if atteso else 'non lascia niente a lui'}: «{c}»")
for x in ("per vedere " * 3000, "to see " * 5000, "per sapere " + "a " * 40_000 + "clicca su", "um " * 30_000 + "zu sehen", "para ver " * 9000, "per vedere " + ", " * 40_000):
    _t = __import__("time").time(); L._TOCCA_A_LUI.search(x)
    ver(__import__("time").time() - _t < 1, f"mai fermo su un testo lungo: {x[:20]}…")

# ---- un'ora o un prezzo detti senza aver letto la pagina che ha davanti: la legge l'app (leggila), una volta (30/12/2026)
APERTA = ("pc_browser_apri", '{"url": "https://museoverdolini.it/biglietti"}', "Browser di Jack, mano 1: «Biglietti» (https://museoverdolini.it/biglietti). Per cliccare usa questi numeri:\n1. link: Orari")
LETTA = ("pc_browser_leggi", '{"mano": 1}', "Mano 1: «Biglietti» (https://museoverdolini.it/biglietti)\nIntero 12 euro")
s = st("quanto costa il biglietto su museoverdolini.it?", VOCI, "museoverdolini.it", [APERTA])
passo = L.leggila(s, "il prezzo «15 euro»")
ver(passo.startswith("pc_browser_leggi {") and '"mano": 1' in passo and s["resta_ancora"].startswith("Il prezzo «15 euro» che avevi scritto"), "la pagina davanti non l'ha letta: la legge l'app", (passo, s.get("resta_ancora")))
ver(L.leggila(st("quanto costa il biglietto su museoverdolini.it?", VOCI, "museoverdolini.it", [APERTA, LETTA]), "il prezzo") == "", "l'ha gia' letta tutta: non si rilegge")
ver(L.leggila(st("quanto costa il biglietto su museoverdolini.it?", VOCI, "museoverdolini.it", [APERTA, ("pc_browser_leggi", '{"mano": 1, "cerca": "prezzo"}', "Mano 1: «Biglietti»: niente")]), "il prezzo") != "", "ne ha letto solo un pezzo: si legge")
ver(L.leggila(st("quanto costa il biglietto su museoverdolini.it?", VOCI, "museoverdolini.it", [APERTA], sul_pc=False), "il prezzo") == "", "non e' un lavoro sul PC: niente")
ver(L.leggila(st("quanto costa il biglietto?"), "il prezzo") == "", "nessuna pagina davanti: non c'e' niente da leggere")

# ---- un comando scritto come elenco: le righe vuote non fermano piu' il server (12.000 righe vuote scritte da un'AI: 5,4 secondi; 30/12/2026)
for x in ("\n" * 12000, "\n " * 12000, "\r\n" * 12000, "- url" + "\n" * 12000, "Ecco:\n" + "\n" * 12000 + "- prezzo: 3 €"):
    _t = __import__("time").perf_counter()
    trovato = L._DATI_DI_UN_COMANDO.search(x)
    ver(__import__("time").perf_counter() - _t < 0.2 and not trovato, f"mai fermo su {len(x)} righe vuote: {x[:12]!r}", __import__("time").perf_counter() - _t)
for x, e_lui in [("- url: https://negoziofaro.test", True), ("Ecco:\n\n\n  - **mano**: 1", True), ("\n\n\t1. `browser` = si", True), ("* Strumento : leggi", True), ("-\n  url: x", True), ("12) \"query\": treni", True), ("- prezzo: 12 €", False), ("- urlo: forte", False), ("url: https://negoziofaro.test", False), ("Vai qui - url: x", False)]:
    ver(bool(L._DATI_DI_UN_COMANDO.search(x)) == e_lui, f"{'un comando' if e_lui else 'non un comando'}: {x!r}")

# Il modulo l'ha gia' mandato l'app, e la risposta dice ancora di premere «Invia»: chi ci crede lo manda due volte (30/12/2026).
import json  # noqa: E402
import time  # noqa: E402

from app import gia_concluso  # noqa: E402

SCRITTO, PARTITO = ("pc_browser_scrivi", '{"nome": "Nome", "testo": "Ugo Verdolini"}', "Browser di Jack"), "MANDATO (l'utente l'aveva confermato). Browser di Jack, mano 1: «Grazie» (https://www.idraulicofaro.test/grazie). 1. link: Home"


def spedito(dice=(), bottone="Invia", esito=PARTITO, dopo=(), **altro):
    gia_concluso._FATTI.clear()
    if dice:
        gia_concluso._FATTI[("u", "c")] = [{"quando": time.time(), "turno": 7, "detto": "", "dove": "idraulicofaro.test", "bottone": bottone, "dice": list(dice), "valori": {}, "ancora": False}]
    return {"username": "u", "conv_id": "c", "turno_suo": 7, "chiesto": "compila il modulo dei contatti e mandalo", "messages": [], "fatti_pc": [SCRITTO, ("pc_browser_clicca", json.dumps({"nome": bottone}), esito), *dopo], **altro}


PRESO, PREMI = ("Messaggio inviato, ti richiamiamo presto",), "Ho compilato il modulo con i tuoi dati. Controlla e clicca su «Invia» quando vuoi."
for frase in (PREMI, "Il modulo è pronto: premi **Invia** quando vuoi.", "Ora devi solo cliccare su Invia.", "Ho compilato tutto. Ora puoi inviare il modulo.", "Il modulo è compilato, ma non l'ho ancora inviato. Vuoi che prema «Invia»?", "The form is ready. Click “Invia” when you want.",
              "Il messaggio non è stato inviato: controlla i dati."):
    detto = L.ha_detto_no(spedito(PRESO), frase)
    ver("Messaggio inviato, ti richiamiamo presto" in detto and "quando vuoi" not in detto and "when you want" not in detto and "?" not in detto, f"gia' mandato: {frase}", detto)
for frase in ("Fatto: il messaggio è partito.", "Ho premuto «Invia» e il sito ha risposto «Messaggio inviato».", "Ho cliccato su Invia: ti richiamano loro.", "Ho inviato il messaggio. Se vuoi mandare un altro messaggio, dimmelo.", "Invia anche una foto a info@idraulicofaro.test.",
              "Per vedere i prezzi clicca su «Servizi»."):
    ver(L.ha_detto_no(spedito(PRESO), frase) == frase, f"resta com'e': {frase}", L.ha_detto_no(spedito(PRESO), frase))
for che, s, attesa in (("il sito non ha risposto niente", lambda: spedito(), "ho premuto «Invia», ma una conferma non l'ho vista"), ("l'app sa che la conferma non si vede", lambda: spedito(senza_conferma="Invia"), "ho premuto «Invia», ma una conferma non l'ho vista"),
                       ("il sito ha detto di no", lambda: spedito(rifiutato=("Invia", "manca il telefono")), ""), ("l'utente non ha dato il permesso", lambda: spedito(esito="NON MANDATO: l'utente non ha confermato."), ""), ("non ha premuto niente", lambda: {**spedito(), "fatti_pc": [SCRITTO]}, ""),
                       ("dopo ha scritto un altro modulo", lambda: spedito(PRESO, dopo=(SCRITTO,)), ""), ("il passo dopo ha lo stesso pulsante", lambda: spedito(esito=PARTITO + " 2. pulsante: Invia"), ""), ("in una tappa che non ha premuto niente", lambda: {**spedito(PRESO), "fatti_pc": []}, ""),
                       ("dopo e' solo tornato alla pagina di partenza", lambda: spedito(PRESO, dopo=(("pc_browser_clicca", '{"nome": "Home"}', "Browser di Jack"),)), "il sito ha risposto «Messaggio inviato")):
    detto = L.ha_detto_no(s(), PREMI)
    ver(attesa in detto and "clicca su" not in detto if attesa else detto == PREMI, che, detto)
gia_concluso._FATTI.clear()

print(f"{bene}/{bene + male}")
sys.exit(1 if male else 0)
