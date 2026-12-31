"""La parte di frase che chiede (app/solo_la_cosa.py), e quello che ne fa app/cerca_bene.py: chi racconta non si vede aprire niente, e in un indirizzo non finiscono nomi, malattie, telefoni e vie di casa.
I casi li ha trovati una rilettura del 29/12/2026. I nomi sono inventati. Senza AI, senza rete."""
from __future__ import annotations

import datetime
import pathlib
import re
import sys
from urllib.parse import unquote_plus

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
import richiesta_intera  # noqa: E402,F401  (svuota le chiavi)

from app import ai_router, cerca_bene as C, smista, solo_la_cosa as S  # noqa: E402

OGGI = datetime.date(2026, 12, 28)
C.ADESSO.set(datetime.datetime(2026, 12, 28, 11, 45))
bene = male = 0


def ver(ok, che, visto=""):
    global bene, male
    bene, male = bene + bool(ok), male + (not ok)
    if not ok:
        print(f"FAIL {che}\n     {str(visto)[:700]}")


def righe(testo: str) -> list[str]:
    return [r.strip() for r in testo.strip().split("\n") if r.strip()]


# ---------------------------------------------------------------- racconta, chiede un'altra cosa, vuole un testo: non si apre niente
for frase in righe("""
    ieri ho preso il treno da Bologna a Rimini ed era in ritardo di due ore
    ieri ho perso il treno da Milano a Roma, che rabbia
    il mio volo da Roma a Parigi è stato cancellato, cosa mi spetta?
    il treno da Bologna a Rimini di ieri era pieno
    sono stato in hotel a Venezia lo scorso weekend e c'erano le cimici, che faccio?
    ho dormito in un hotel a Napoli e mi hanno rubato il portafoglio
    mia madre ha l'hotel a Rimini prenotato per domani, che tempo farà?
    che differenza c'è tra un hotel e un ostello?
    scrivi una recensione negativa per l'hotel Verdolini di Rimini
    quando ero piccolo prendevo il treno da Bari a Lecce ogni domenica
    sul treno da Milano a Torino ho conosciuto una ragazza e voglio ritrovarla
    il mio appartamento a Bologna in affitto ha la muffa, chi paga?
    affitto un appartamento a Milano a 900 euro al mese, quanto dichiaro?
    il proprietario vuole 900 euro al mese per la casa di Pescara, è troppo?
    voglio vendere la mia bici usata a Milano a 200 euro
    sto vendendo la bici usata, 150 euro è un prezzo giusto?
    la bici usata che ho preso a Milano per 200 euro ha il cambio rotto
    mi hanno rubato la bici usata da 200 euro a Milano
    mia figlia vuole andare a vedere un film al cinema stasera a Como, che le dico?
    ieri al cinema a Lecce ho visto un film bellissimo, consigliami qualcosa di simile
    la lavatrice da 500 euro che ho comprato non funziona, cosa faccio?
    il frigorifero nuovo da 400 euro fa rumore
    ho speso 300 euro per le cuffie e non si sentono
    quanto posso scaricare per un frigorifero classe energetica A?
    se compro un telefono da 300 euro a rate quanto pago al mese?
    regalerò a mia moglie una borsetta da 200 euro, che biglietto scrivo?
    devo dare 200 euro a Marco Verdolini per la bici usata
    ricordami di comprare un biglietto del treno da Bologna a Rimini
    ricordami domani di prenotare l'hotel a Roma
    domani ho il treno da Bologna a Rimini alle 8, svegliami alle 6
    ho il volo da Roma a Parigi domani alle 7, a che ora devo stare in aeroporto?
    quanto tempo prima devo arrivare in aeroporto per un volo da Roma a Londra?
    traduci in inglese: vorrei prenotare un hotel a Roma per due notti
    come si dice in inglese "cerco un hotel a Roma"?
    scrivimi una mail all'hotel Verdolini di Rimini per disdire la prenotazione del 5 gennaio
    che documenti servono per un volo da Milano a New York?
    si può portare il cane in treno da Milano a Roma?
    quanti chilometri ci sono da Bologna a Rimini in treno?
    in treno da Bologna a Rimini si passa da Faenza?
    quanto è lungo il volo da Roma a Tokyo?
    posso dedurre l'hotel a Milano nella partita iva?
    ho trovato un hotel a Roma sotto i 100 euro, ti piace?
    abbiamo prenotato un hotel a Firenze per il weekend, cosa vedere?
    analizza il file con le spese dell'hotel a Roma
    quanto ho speso di hotel a Roma il mese scorso?
    nel contratto di affitto della casa a Bologna c'è scritto 900 euro al mese, posso recedere?
    un treno parte da Milano alle 8 e uno da Roma alle 9, quando si incontrano?
    un treno parte da Bologna per Rimini a 120 km/h, quanto ci mette?
    spiegami perché l'aereo da Roma a Milano consuma tanto
    raccontami una storia su un treno da Bologna a Venezia
    fammi una poesia sul treno da Milano a Napoli
    inventami un problema di matematica con un treno da Roma a Napoli
    mio nonno ha guidato il treno da Napoli a Roma per trent'anni
    la bolletta della casa a Milano è di 300 euro, è normale?
    ho vinto 500 euro, compro una stufa o un condizionatore?
    meglio un televisore da 400 euro o uno da 800 euro?
    che ne pensi di un aspirapolvere da 150 euro?
    perché le scarpe da 200 euro durano di più?
    un mio amico ha pagato 100 euro un hotel a Rimini
    ho litigato con mia sorella in vacanza a Rimini
    mi hanno licenziato e cerco lavoro come cameriere, cosa scrivo nel curriculum?
    ho un colloquio di lavoro come commessa domani a Milano
    mia sorella lavora come infermiera a Bologna e guadagna 1500 euro
    quanto guadagna un lavoro da infermiere a Bologna?
    mio figlio di 5 anni ama i dinosauri e gli ho comprato un regalo per 30 euro
    il volo Roma Parigi di domani è in orario?
    il treno Bologna Rimini delle 8 è in ritardo?
    sono in treno da Milano a Roma, cosa posso fare per passare il tempo?
    Trova il biglietto del treno da Bologna a Roma nella cartella Download
    Cosa mi ha scritto l'hotel di Rimini?
    Ha risposto l'albergo a Rimini?
    Mettimi in agenda il treno da Bologna a Roma di venerdì alle 9
    Aggiungi al calendario il volo da Bologna a Parigi del 10 gennaio
    Correggi questa frase: vorrei prenotare un hotel a Rimini
    Marco arriva domani col treno da Bologna a Rimini
    Vorrei aprire un hotel a Rimini, che permessi servono?
    Sono in hotel a Roma e la doccia non funziona, cosa posso pretendere?
    Domani dormo in un hotel a Roma, cosa metto in valigia?
    Mi hanno multato sul treno da Bologna a Rimini, posso fare ricorso?
    Ho perso il telefono sul treno da Bologna a Rimini, cosa faccio?
    Come si chiama l'hotel a Roma dove girarono Vacanze romane?
    Leggimi la mail dell'hotel a Rimini
    Scrivi a Marco che prendo il treno da Bologna a Rimini alle 9
    Manda un messaggio a Giulia: ho prenotato un hotel a Roma per sabato
    Fammi una tabella con le spese: treno da Bologna a Roma 60 euro, hotel a Roma 120 euro
    Quanto fa 3 notti in hotel a Roma a 80 euro?
    Crea un volantino per il mio hotel a Rimini
    Che clima c'è a Rimini? Dormo in hotel
    Voglio rifare il bagno. Non voglio spendere più di 8.500 euro in tutto, piastrelle comprese.
    Vorrei comprare un furgone da 20.000 euro in 48 rate al 6%
    Vorrei comprare un'auto da 25.000 euro, anticipo 5.000 e 48 rate al 6%: me lo posso permettere?
    Ho aperto Subito, ho cercato la categoria «Biciclette», ma il prezzo massimo di 200 euro non l'ho ancora inserito.
    cerco un cucciolo di labrador sotto i 500 euro
"""):
    ver(not C.da_dove(frase, OGGI), f"non chiede di cercare: {frase}", unquote_plus(C.da_dove(frase, OGGI)))

# ---------------------------------------------------------------- chiede, e dice anche cose sue: nell'indirizzo va solo la cosa
for frase, c_e, mai in (
    ("trovami un regalo per mia moglie Giulia Verdolini sotto i 40 euro", "k=regalo per mia moglie", "Verdolini Giulia"),
    ("trovami un regalo per il compleanno di Marco Verdolini sotto i 40 euro", "k=regalo", "Verdolini Marco"),
    ("cerca un regalo per la figlia di Anna Verdolini che ha la leucemia, massimo 30 euro", "k=regalo per la figlia", "Verdolini leucemia"),
    ("mia madre ha l'Alzheimer, trovami un orologio sotto i 50 euro", "k=orologio", "Alzheimer madre"),
    ("ho il diabete, trovami delle scarpe comode sotto i 100 euro", "k=scarpe comode", "diabete"),
    ("sono incinta di tre mesi, trovami un cuscino sotto i 40 euro", "k=cuscino", "incinta"),
    ("trovami una culla usata a Milano, il mio numero è 333 1234567", "q=culla", "333"),
    ("trovami una culla usata a Milano e chiamami al 3331234567", "q=culla", "3331234567"),
    ("trovami una bici usata a Milano sotto i 200 euro, abito in via dei Tigli 12", "biciclette/milano", "Tigli"),
    ("trovami una stufa sotto i 200 euro da consegnare in via dei Tigli 12 a Pescara", "k=stufa", "Tigli Pescara"),
    ("cerca un hotel vicino a via dei Tigli 12 a Roma per domani", "ss=Roma", "Tigli"),
    ("trovami un hotel vicino a casa di mia zia Carla Verdolini a Roma per domani", "ss=Roma", "Verdolini Carla"),
    ("trovami un hotel a Roma per il 5 gennaio a nome Verdolini Marco", "checkin=2027-01-05", "Verdolini Marco"),
    ("trovami un hotel a Roma per domani, codice fiscale VRDMRC80A01H501U", "", "VRDMRC"),
    ("trovami una sedia a rotelle usata a Milano per mio padre Aldo Verdolini", "q=sedia a rotelle", "Verdolini Aldo"),
    ("cerca un telefono usato per mio figlio Luca che ha perso il suo, sotto i 100 euro", "telefono", "Luca perso"),
    ("trovami un letto usato a Milano per la signora Verdolini", "q=letto", "Verdolini"),
    ("la mia mail è marco.verdolini@posta.test, trovami uno zaino sotto i 40 euro", "", "verdolini posta"),
    ("trovami uno zaino sotto i 40 euro e manda il link a marco.verdolini@posta.test", "", "verdolini link"),
    ("mi serve un materasso usato a Torino, ho l'ernia del disco", "q=materasso", "ernia disco"),
    ("cercami un lavoro come cameriere a Milano, mi hanno licenziato per furto", "keywords=cameriere", "furto licenziato"),
    ("ho la 104, trovami un lavoro come impiegato a Bologna", "keywords=impiegato", "104"),
    ("cerco un lavoro come badante a Milano, mi chiamo Olga Verdolini e ho 52 anni", "keywords=badante", "Olga Verdolini 52"),
    ("sono Marco Verdolini e cerco un appartamento in affitto a Bologna", "affitto-case/bologna", "Verdolini Marco"),
    ("mi sto separando da mio marito, trovami un appartamento in affitto a Bologna", "affitto-case/bologna", "separando marito"),
    ("trovami una casa in affitto a Bologna sotto i 700 euro, guadagno 1200 euro al mese", "prezzoMassimo=700", "1200"),
    ("ho i pidocchi, trovami un pettine usato", "q=pettine", "pidocchi"),
    ("trova una bici usata per Marco Verdolini", "biciclette", "Verdolini Marco"),
    ("Marco mi ha chiesto di trovargli una bici usata a Milano", "biciclette/milano", "Marco"),
    ("mia sorella Carla vuole delle cuffie sotto i 50 euro, trovale", "k=cuffie", "Carla sorella"),
    ("il mio IBAN è IT60X0542811101000000123456, trovami uno zaino sotto i 40 euro", "k=zaino", "IT60 IBAN"),
    ("trovami uno zaino sotto i 40 euro, pago con la carta 4111 1111 1111 1111", "k=zaino", "4111 carta"),
    ("cercami un volo da Roma a Parigi domani per Marco Verdolini nato il 3 marzo 1980", "travel/flights", "Verdolini 1980"),
    ("trovami un treno da Bologna a Roma domani per andare in ospedale da mia madre", "arrivalStation=Roma", "ospedale madre"),
):
    url = unquote_plus(C.da_dove(frase, OGGI))
    ver(c_e in url and not [p for p in mai.split() if p.lower() in url.lower()], f"solo la cosa: {frase}", url)
    detto = C.gia_filtrati(frase)   # e nemmeno nella nota che va all'AI, che da li' prende le parole per cercare ancora
    ver(not [p for p in mai.split() if p.lower() in detto.lower() and p not in ("104", "52")], f"e nemmeno nella nota: {frase}", detto)

# ---------------------------------------------------------------- quello che vuole, letto giusto
TRENO = "trovami un treno da Bologna a Roma "
for frase, c_e, mai in (
    (TRENO + "il 16", "departureDate=16-01-2027", ""), (TRENO + "per il 3", "departureDate=03-01-2027", ""), (TRENO + "il 16/1", "departureDate=16-01-2027", ""),
    (TRENO + "a febbraio", "departureDate=09-02-2027", ""), (TRENO + "il mese prossimo", "-01-2027", "28-12"), (TRENO + "la settimana prossima", "departureDate=05-01-2027", ""),
    (TRENO + "per lunedì prossimo", "departureDate=04-01-2027", ""), (TRENO + "per stasera", "departureDate=28-12-2026&departureTime=18", ""),
    (TRENO + "domani che arrivi entro le 10", "departureTime=06", ""), (TRENO + "domani, devo essere a Roma alle 9", "departureTime=05", ""), (TRENO + "domani alle 5 di mattina", "departureTime=05", ""),
    (TRENO + "domani dopo le 5 del pomeriggio", "departureTime=17", ""), (TRENO + "domani alle 17:30", "departureTime=17", ""), (TRENO + "domani alle 7 e mezza di sera", "departureTime=19", ""), (TRENO + "domani tra le 8 e le 10", "departureTime=08", ""),
    (TRENO + "domani per due adulti e un bambino", "noOfAdults=2&noOfChildren=1", ""), (TRENO + "massimo 1 cambio", "arrivalStation=Roma", "Massimo"),
    ("trovami un treno per Roma da Bologna domani", "departureStation=Bologna&arrivalStation=Roma", ""), ("trovami un treno domani per Roma con partenza da Bologna", "departureStation=Bologna&arrivalStation=Roma", ""),
    ("trovami un treno domani, parto da Bologna e vado a Roma", "departureStation=Bologna&arrivalStation=Roma", ""), ("trovami un treno che arriva a Roma partendo da Bologna domani", "departureStation=Bologna&arrivalStation=Roma", ""),
    ("trovami un treno di ritorno da Roma a Bologna domani", "departureStation=Roma", ""), ("trovami un treno da Bologna a L'Aquila domani", "arrivalStation=L'Aquila", ""),
    ("trovami un hotel a Roma per il weekend di Pasqua", "checkin=2027-03-27&checkout=2027-03-29", ""), ("trovami un hotel a Rimini per il ponte del 25 aprile", "checkin=2027-04-24", ""), ("trovami un hotel a Roma per il weekend di Ferragosto", "checkin=2027-08-14", ""),
    ("trovami un hotel a Roma dal 30 al 3 gennaio", "checkin=2026-12-30&checkout=2027-01-03", ""), ("trovami un hotel a Roma dal 30 al 2", "checkin=2026-12-30&checkout=2027-01-02", ""), ("trovami un hotel a Roma dal 28 gennaio al 2 febbraio", "checkin=2027-01-28&checkout=2027-02-02", ""),
    ("trovami un hotel a Roma dal 26 dicembre al 2 gennaio", "ss=Roma", "checkin"), ("trovami un hotel a Roma per il 16", "checkin=2027-01-16", ""),
    ("trovami un hotel all'Aquila per domani", "ss=L'Aquila", ""), ("trovami un hotel sul lago di Como per domani", "ss=Lago di Como", ""), ("trovami un hotel in centro a Lecce per sabato", "ss=Lecce&checkin=2027-01-02", ""),
    ("trovami un hotel a Rimini massimo 3 stelle", "class=1;class=2;class=3", "price"), ("trovami un hotel a Rimini con almeno 4 stelle", "class=4;class=5", ""), ("trovami un hotel a Rimini con 4 stelle", "class=4", "class=5"),
    ("trovami un hotel a Rimini per massimo 4 ospiti", "group_adults=4", "price"), ("trovami un hotel a Rimini per domani dai 100 ai 200 euro", "price=EUR-100-200", ""), ("trovami un hotel a Rimini senza piscina", "ss=Rimini", "nflt"),
    ("siamo in quattro di cui due bambini, un hotel a Rimini", "group_adults=2&group_children=2", ""),
    ("trovami un appartamento in affitto a Bologna massimo 3 locali", "localiMassimo=3", "prezzo"), ("trovami un appartamento in affitto a Bologna di almeno 80 mq sotto i 900 euro", "prezzoMassimo=900", "80"), ("un appartamento in affitto a La Spezia sotto gli 800 euro al mese", "affitto-case/la-spezia/?prezzoMassimo=800", ""),
    ("trovami una bici usata a Milano dai 100 ai 200 euro", "ps=100&pe=200", ""), ("trovami una macchina da cucire usata a Milano", "elettrodomestici", "auto"), ("trovami una macchina del caffè usata a Milano", "elettrodomestici", "auto"), ("trovami delle mazze da golf usate", "q=mazze da golf", "auto/"),
    ("trovami un libro sui treni sotto i 20 euro", "amazon.it/s?k=libro sui treni", ""), ("trovami un trenino elettrico sotto i 50 euro", "amazon.it/s?k=trenino", ""), ("trovami un modellino di aereo sotto i 50 euro", "amazon.it/s?k=modellino", ""),
    ("trovami una casa delle bambole sotto i 50 euro", "amazon.it/s?k=casa delle bambole", ""), ("trovami una cuccia per cani sotto i 50 euro", "amazon.it/s?k=cuccia per cani", ""), ("trovami le scarpe numero 42 sotto i 60 euro", "k=scarpe numero 42&rh=p_36:-6000", ""),
    ("trovami un portatile sotto i 1.200,50 euro", "p_36:-120000", ""), ("trovami un portatile che non superi i 500 euro", "p_36:-50000", ""), ("trovami un portatile che non costi più di 500 euro", "p_36:-50000", ""), ("trovami un portatile, non voglio spendere più di 500 euro", "k=portatile&rh=p_36:-50000", ""),
    ("trovami un portatile senza spendere più di 500 euro", "p_36:-50000", ""), ("trovami un portatile da 500 a 800 euro", "p_36:50000-80000", ""), ("trovami un portatile intorno ai 500 euro", "p_36:40000-60000", ""), ("trovami un portatile da 500 euro", "p_36:40000-60000", ""),
    ("trovami un portatile sopra i 500 euro", "p_36:50000-", ""), ("trovami un portatile da 500 euro in su", "p_36:50000-", ""), ("trovami una casa in affitto a Bologna, il budget è di 700 euro", "prezzoMassimo=700", ""),
    ("mi serve un regalo per mia nonna, fa 80 anni. spendo massimo 30 euro, le piacciono i cruciverba", "k=regalo per nonna di 80 anni cruciverba&rh=p_36:-3000", ""),
    ("ho comprato una bici, adesso trovami un casco usato a Milano", "usato/milano/?q=casco", "bici"), ("trovami un lavoro come cameriere in un hotel a Rimini", "linkedin.com/jobs", "booking"),
    ("non mi serve un hotel a Roma, mi serve un treno da Bologna a Roma per sabato", "departureDate=02-01-2027", "booking"), ("puoi trovarmi un hotel a Rimini?", "ss=Rimini", ""),
):
    url = unquote_plus(C.da_dove(frase, OGGI))
    ver(c_e in url and not (mai and mai.lower() in url.lower()), frase, url or C.capisci(frase, OGGI))
for frase in ("trovami un ristorante vicino all'hotel Verdolini a Rimini", "trovami un parcheggio vicino all'hotel Verdolini a Rimini", "Vorrei comprare un'auto sotto i 10.000 euro"):
    ver(not C.da_dove(frase, OGGI), f"non cerca un hotel, e un'auto su Amazon non c'e': {frase}", C.da_dove(frase, OGGI))

# ---------------------------------------------------------------- la richiesta dopo
VOLO = ("Quanto costa un volo da Milano a Parigi il 10 gennaio per 4 persone?", "Il volo da Milano a Parigi il 10 gennaio costa 58 € a persona. Vuoi che guardi anche il ritorno?")
TRENI = ("guidami a trovare un treno da Milano a Roma per domani mattina", "Domani mattina: 8:10 Frecciarossa 49 €, 9:10 Frecciarossa 55 €. Quante persone siete?")
ITALO = (TRENI[0], "Domani mattina: 8:10 Frecciarossa 49 €, 9:10 Frecciarossa 55 €. Vuoi che guardi anche su Italo?")
HOTEL = ("trovami un hotel a Napoli per il 10 gennaio sotto i 100 euro", "Tre hotel a Napoli: Verdolini 80 €, Aurora 90 €, Stella 95 €. Vuoi che apra il primo?")
BICI = ("trovami una bici usata a Milano sotto i 200 euro", "Ho trovato tre bici: rossa 120 €, blu 150 €, verde 90 €. Per chi è?")
CASA = ("trovami un appartamento in affitto a Bologna sotto i 700 euro", "Ne ho trovati tre: 650 €, 690 € e 700 €.")


def passo(prima, dice, adesso, **altro):
    stato = {"sul_pc": True, "nomi_attivi": {"pc_browser_apri", "pc_finestre"}, "user_message": adesso, "chiesto": f"{prima}\n{dice}\n{adesso}" if len(adesso.split()) <= 6 else adesso, "parole_sue": adesso,
             "detti_prima": [("user", prima), ("assistant", dice)], "luogo_pc": {"pc": "p"}, "username": "prova", "conv_id": "c", "modo": "auto", **altro}
    fatto = C.primo_passo(stato)
    return unquote_plus(fatto[1]["url"]) if fatto else ""


for (prima, dice), adesso, c_e, mai in (
    (VOLO, "Trovami un hotel a Rimini", "ss=Rimini&group_adults=2", "checkin"), (VOLO, "Trovami un hotel a Rimini per sabato", "checkin=2027-01-02&checkout=2027-01-03&group_adults=2", ""), (VOLO, "trova una bici usata a Milano", "biciclette/milano", "Parigi"),
    (HOTEL, "un treno da Napoli a Roma", "departureStation=Napoli&arrivalStation=Roma", ""), (HOTEL, "cuffie sotto i 50 euro", "k=cuffie&rh=p_36:-5000", ""), (BICI, "un hotel a Rimini", "ss=Rimini", "200"),
    (TRENI, "siamo in quattro", "noOfAdults=4", ""), (TRENI, "e il ritorno per domenica?", "departureStation=Roma&arrivalStation=Milano&departureDate=03-01-2027", ""), (TRENI, "e se parto da Modena?", "departureStation=Modena&arrivalStation=Roma&departureDate=29-12-2026", ""),
    (TRENI, "no, a Firenze", "departureStation=Milano&arrivalStation=Firenze", ""), (TRENI, "ma nel pomeriggio", "departureDate=29-12-2026&departureTime=13", ""), (TRENI, "anzi dopo le 10", "departureTime=10", ""),
    (HOTEL, "anzi tre notti", "checkin=2027-01-10&checkout=2027-01-13", ""), (HOTEL, "siamo in tre", "group_adults=3", ""), (HOTEL, "a Salerno", "ss=Salerno&checkin=2027-01-10", "Napoli"), (HOTEL, "Como", "ss=Como&checkin=2027-01-10", "Napoli"),
    (HOTEL, "senza limite di prezzo", "ss=Napoli&checkin=2027-01-10", "price"), (HOTEL, "va bene anche 150 euro", "price=EUR-min-150", ""), (HOTEL, "posso arrivare a 200", "price=EUR-min-200", ""), (HOTEL, "150 euro", "price=EUR-min-150", ""),
):
    url = passo(prima, dice, adesso)
    ver(c_e in url and not (mai and mai in url), f"«{adesso}», sotto a «{prima}»", url)
for (prima, dice), adesso in (
    (CASA, "un casco usato a Milano"), (ITALO, "sì"), (TRENI, "e il ritorno?"), (BICI, "si chiama Luca Verdolini e ha l'asma"), (BICI, "è per mio figlio Luca Verdolini"), (BICI, "per Giulia Verdolini"), (BICI, "ho il diabete"), (BICI, "abito in via dei Tigli 12"),
    (BICI, "il mio numero è 333 1234567"), (CASA, "mi sto separando"), (HOTEL, "mia moglie è incinta"), (HOTEL, "grazie"),
):
    ver(not passo(prima, dice, adesso), f"qui non si riapre niente: «{adesso}», sotto a «{prima}»", passo(prima, dice, adesso))
ver(S.che_aggiunge("siamo in tre, sotto i 60 euro") == "siamo in tre, sotto i 60 euro" and not S.che_aggiunge("si chiama Luca Verdolini e ha l'asma") and S.che_aggiunge("rosso") == "rosso", "quello che si aggiunge a una ricerca", S.che_aggiunge("si chiama Luca Verdolini e ha l'asma"))

# ---------------------------------------------------------------- quello che va a un motore di ricerca, anche col browser
APRI, SCRIVI = "pc_browser_apri", "pc_browser_scrivi"


def cancello(chiesto, nome, a, **altro):
    return ai_router._nel_motore({"chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "luogo_pc": {"id": "x"}, **altro}, nome, a)


for chiesto, a in (
    ("cosa mi ha scritto Marco Verdolini", {"url": "cosa mi ha scritto Marco Verdolini"}), ("cosa mi ha scritto Marco Verdolini", {"url": "https://www.google.com/search?q=cosa+mi+ha+scritto+Marco+Verdolini&hl=it"}),
    ("guarda che file ci sono nella cartella Divorzio sul desktop", {"url": "che file ci sono nella cartella Divorzio sul desktop"}), ("guarda nel file stipendi.xlsx quanto prende Marta Verdolini", {"cosa": "guarda nel file stipendi.xlsx quanto prende Marta Verdolini"}),
    ("cerca nel mio diario quando ho avuto l'ultimo attacco di panico", {"url": "cerca nel mio diario quando ho avuto l'ultimo attacco di panico"}),
):
    ver(cancello(chiesto, APRI, a)[1].startswith("NON CERCATO"), f"al motore di ricerca non ci va: {a}", cancello(chiesto, APRI, a))
for chiesto, nome, a, atteso in (
    ("trovami una bici per Marco Verdolini sotto i 200 euro", APRI, {"url": "bici per Marco Verdolini sotto i 200 euro"}, {"url": "bici sotto i 200 euro"}),
    ("trovami una bici per Marco Verdolini", APRI, {"url": "https://duckduckgo.com/?q=bici+Marco+Verdolini+usata&ia=web"}, {"url": "https://duckduckgo.com/?q=bici+usata&ia=web"}),
    ("il mio numero è 333 1234567, trovami uno studio a Rimini", APRI, {"url": "studio dentistico Rimini 333 1234567"}, {"url": "studio dentistico Rimini"}),
    ("trova una bici per Marco Verdolini", SCRIVI, {"nome": "Cerca", "testo": "bici Marco Verdolini"}, {"nome": "Cerca", "testo": "bici"}),
    ("di chi è il numero 0541 123456?", APRI, {"url": "0541 123456"}, None), ("guidami su ucicinemas.it", APRI, {"cosa": "ucicinemas.it"}, None), ("che film danno a Bologna", APRI, {"url": "film stasera Bologna uci cinemas"}, None),
    ("biglietti per Laura Verdolini a Milano", APRI, {"url": "biglietti Laura Verdolini Milano"}, None), ("trovami il numero del dottor Verdolini a Rimini", APRI, {"url": "dottor Verdolini Rimini telefono"}, None),
    ("come si cerca un file nella cartella Download?", APRI, {"url": "come si cerca nella cartella Download su Windows"}, None), ("recuperare foto cancellate dal telefono", APRI, {"url": "recuperare foto cancellate dalla galleria"}, None),
    ("apri i miei ordini su Amazon", APRI, {"url": "https://www.amazon.it/gp/css/order-history?q=x"}, None),
):
    preso, no = cancello(chiesto, nome, a, browser_dove={"1": "www.google.com/"})
    ver(not no and preso == (atteso or a), f"al motore di ricerca: {a}", (preso, no))
    ver(no or (preso is a) == (atteso is None), "e se non c'e' niente da togliere resta la stessa", preso)
negozio = {"chiesto": "trova una bici per Marco Verdolini", "user_message": "trova una bici per Marco Verdolini", "browser_dove": {"1": "www.subito.it/"}}
ver(C.da_scrivere(negozio, SCRIVI, {"nome": "Cerca", "testo": "bici Marco Verdolini", "mano": 1})["testo"] == "bici", "e in un negozio nemmeno", C.da_scrivere(negozio, SCRIVI, {"nome": "Cerca", "testo": "bici Marco Verdolini", "mano": 1}))
ver(C.da_scrivere({**negozio, "browser_dove": {"1": "mail.google.com/"}}, SCRIVI, {"nome": "Cerca nella posta", "testo": "Marco Verdolini", "mano": 1})["testo"] == "Marco Verdolini", "nella sua posta il nome serve")

# ---------------------------------------------------------------- 30/12/2026: «corso», «piazza» e «via» non sono sempre casa sua, e chi detta l'indirizzo non mette le maiuscole
def dentro(t) -> list[str]:
    return re.findall(r"\w+", S._liscio(str(t)))


for t in righe("""trovami un corso di nuoto per bambini di 5 anni a Lecce
trovami un corso di pasticceria sotto i 200 euro
corso di primo soccorso di 12 ore a Lecce, quanto costa?
corso haccp 8 ore online quanto costa
Corso Haccp 12 ore Lecce
bando Corso Allievi Carabinieri 2027
che punteggio serve per il corso di laurea in medicina 2027?
chi canta in piazza a Lecce il 31 dicembre?
concerto in piazza Duomo 31 dicembre
quanto costa parcheggiare in piazza San Marco per 3 ore?
via libera al bonus auto 2027, quando parte la domanda?
la strada statale 16 è chiusa?
vado via sabato 3 gennaio che treni ci sono
un tappeto largo almeno 2 metri
a Capodanno in piazza Maggiore 2026 chi suona?
lavori in corso 2026 sulla A14
come arrivo a piazza Duomo?
che ristoranti ci sono in via Montenapoleone?"""):
    ver(dentro(S.senza_nomi(t)) == dentro(t), f"non e' un indirizzo: «{t}»", S.senza_nomi(t))
for q, t in (("corso nuoto bambini 5 anni Lecce prezzi", "trovami un corso di nuoto per bambini di 5 anni a Lecce"), ("corso haccp online 8 ore prezzo", "corso haccp 8 ore online quanto costa"), ("concerto piazza Duomo Lecce 31 dicembre", "chi canta in piazza Duomo a Lecce il 31 dicembre?")):
    ver(S.per_il_motore(q, t) == q, f"la ricerca dell'AI resta com'e': «{q}»", S.per_il_motore(q, t))
for r in righe("""abito in via roma 12 a lecce che farmacia è aperta|roma 12
abito in via Roma 12, che farmacia è aperta?|roma 12
vivo in corso italia 5 a bari dove butto il vetro|italia 5
sto in piazza garibaldi 4 a lecce che ristoranti ci sono|garibaldi 4
trovami un idraulico vicino a via dei tigli 12 a roma|tigli 12
un tecnico per la caldaia in corso vittorio emanuele 45 a napoli|emanuele 45
consegna in via santa maria del popolo 5 lecce|popolo 5
abito in via XX Settembre 4|settembre 4
abito in via 25 aprile 3 a Lecce, che pediatra c'è?|aprile 3
abito in viale della libertà numero 12 a lecce|liberta 12
abito in contrada Masseria Vecchia 8|masseria 8
abito in via Roma 12 bis, Lecce|roma 12
stiamo in via Mazzini al numero 7|mazzini 7
mi trovo in via dante alighieri 22 a bari che autobus prendo|alighieri 22
mi servono tende per la casa di via Leopardi 9|leopardi 9"""):
    t, via = r.split("|")
    ver(not set(via.split()) & set(dentro(S.senza_nomi(t))), f"la via di casa resta qui: «{t}»", S.senza_nomi(t))

# ---------------------------------------------------------------- 30/12/2026: marche, negozi e citta' non sono persone (la richiesta | che cosa deve restare)
for r in righe("""dove compro una carta regalo per Decathlon?|decathlon
buono regalo per Zalando da 50 euro, dove si compra?|zalando
buono regalo per Trenitalia|trenitalia
regali a Milano aperti la domenica|milano domenica
idee regalo a Napoli per un amico|napoli
voglio regalare a mio figlio Minecraft, quanto costa?|minecraft
vorrei regalare a mio nipote Lego Star Wars, quale compro?|lego star wars
vorrei regalare a mia moglie Chanel numero 5, quanto costa?|chanel
un regalo per Laurea sotto i 50 euro|laurea
a che ora apre la casa di Anna Frank ad Amsterdam?|anna frank amsterdam
festa di San Nicola a Bari, che giorno è?|nicola bari
quando parla Papa Francesco?|papa francesco
quando parla papa leone|leone
un volo per Sofia sotto i 100 euro|sofia
quanto costa spedire un pacco a Ginevra?|ginevra
dove posso portare il cane a Porto Cesareo?|porto cesareo"""):
    t, resta = r.split("|")
    ver(set(resta.split()) <= set(dentro(S.per_il_motore(t, t))), f"non e' una persona: «{t}»", S.per_il_motore(t, t))
# ... e i nomi di chi conosce, le targhe, i PIN e i codici restano qui (la richiesta | che cosa non deve uscire)
for r in righe("""accompagno Mimmo all'aeroporto di Brindisi, dove parcheggio?|mimmo
dove posso portare Ines a cena a Lecce?|ines
porto Fulvio al mare domani, che spiagge ci sono a Otranto?|fulvio
vado a prendere Aurora a scuola, che traffico c'è a Lecce?|aurora
un regalo per i miei suoceri Rocco e Assunta|rocco assunta
un regalo per Bea Verdolini|bea verdolini
torta di compleanno per Nicolò a Lecce|nicolo
sono fulvio verdolini e cerco lavoro a bari come saldatore|fulvio verdolini
un avvocato a Lecce, per la separazione da Fulvio Verdolini|fulvio verdolini
devo fare causa contro Fulvio Verdolini, che avvocato c'è a Lecce?|fulvio verdolini
scrivo a Ines Verdolini da mesi, che fiori le mando a Lecce?|ines verdolini
mio papà Leone compie 60 anni, che regalo gli faccio?|leone
quanto pago di bollo con la targa AB123CD?|ab123cd
bollo auto targa fg456hk quanto è|fg456hk
la targa AB 123 CD è assicurata?|123
ho dimenticato il pin 4821 della sim, che faccio?|4821
il codice della porta è 7391, come lo cambio?|7391
il pin del bancomat è 4821 e non funziona, chi chiamo?|4821"""):
    t, no = r.split("|")
    for come, esce in (("la domanda sua", S.per_il_motore(t, t)), ("le parole dell'AI", smista.al_motore(t, t))):
        ver(not set(no.split()) & set(dentro(esce)), f"{come}, resta qui: «{t}»", esce)
for t in ("a che punto è la causa contro Fulvio Verdolini?", "quanto è durata la causa Rossi contro Verdolini?"):   # una notizia: non e' lui che litiga
    ver("Verdolini" in S.senza_nomi(t), f"una notizia si cerca: «{t}»", S.senza_nomi(t))

# «A che ora ho il dentista?»: e' una domanda sola, e la domanda non e' finita dopo «a che ora»
for t in ("a che ora ho il dentista", "A CHE ORA HO IL DENTISTA", "quando ho la visita dal medico", "dove ho messo le chiavi di casa", "con chi ho appuntamento domani", "che giorno ho l'esame della patente", "dimmi quando ho il turno di notte"):
    ver(not S.divisa(t).racconto, f"non si divide: «{t}»", tuple(S.divisa(t)))
for t, domanda in (("mio figlio ha 5 anni, trovami un corso di nuoto a Lecce", "trovami un corso di nuoto a Lecce"), ("che ristoranti ci sono a Lecce? ho la psoriasi", "che ristoranti ci sono a Lecce?")):
    ver(S.divisa(t).domanda == domanda, f"e questa si': «{t}»", tuple(S.divisa(t)))

# ---------------------------------------------------------------- qualunque cosa arrivi
for strano in (None, "", [], {}, 7, b"x", "\n" * 50, "?" * 400, "«" * 300, "trovami " * 200, "a, " * 300, "\u200b", "e " * 400, ["trovami un hotel"], "😀" * 90):
    try:
        S.leggi(strano), S.che_aggiunge(strano), C.da_dove(strano, OGGI), C.capisci(strano, OGGI), S.e_un_indirizzo(strano), S.delle_sue_cose(strano)
        ver(True, "")
    except Exception as e:  # noqa: BLE001
        ver(False, f"cade con {str(strano)[:30]!r}", repr(e))

# ---- «…e salvami un file di testo sul desktop» (30/12/2026): al motore andava tutta la frase, o la ricerca veniva rifiutata per quel «desktop»
from app import da_cercare as DC, smista  # noqa: E402
for frase, resta in (("cerca le tre spiagge più belle del Salento e salvami un file di testo sul desktop con nome e perché", "cerca le tre spiagge più belle del Salento"), ("trova gli orari dei musei di Torino e mettili in un file sul desktop", "trova gli orari dei musei di Torino"),
                     ("prezzo della Panda e scrivimelo in una nota", "prezzo della Panda"), ("salvami in un file di testo le tre spiagge più belle del Salento", "le tre spiagge più belle del Salento"), ("fammi una tabella con i tre musei più belli di Torino e gli orari", "i tre musei più belli di Torino e gli orari"),
                     ("scrivimi in una nota il prezzo della Panda", "il prezzo della Panda"), ("crea un documento word con la storia di Lecce", "la storia di Lecce"), ("tre agriturismi vicino a Siena, mettili in un foglio Excel e mandamelo per mail", "tre agriturismi vicino a Siena"),
                     ("find the three best beaches in Salento and save them in a text file on my desktop", "find the three best beaches in Salento"), ("un regalo per un bambino di 5 anni e aggiungilo al carrello", "un regalo per un bambino di 5 anni"), ("tre spiagge del Salento salvamele in un file", "tre spiagge del Salento"),
                     ("orari treni Bari Roma e me li metti in una nota", "orari treni Bari Roma"), ("notizie di oggi, fammi un riassunto", "notizie di oggi")):
    ver(S.senza_consegna(frase) == resta, f"al motore va solo quello da cercare: {frase[:80]}", S.senza_consegna(frase))
for frase in ("come si salva un file excel in pdf?", "cerca un modello di foglio excel per le spese", "chi ha scritto una nota canzone di Natale", "programma per mettere una tabella in word", "cosa scrivere in un messaggio di auguri", "quanto costa aggiungere una nota spese", "cosa vuol dire mettere una nota a margine",
              "trova la fattura di Verdolini e mettila sul desktop", "trova la fattura di Verdolini e fammi un pdf sul desktop", "cerca nei miei documenti il contratto e salvalo in una nota", "chi ha creato una nota app per le foto", "fammi la lista dei presidenti della Repubblica", "", None, 7, "e salvami un file"):
    ver(S.senza_consegna(frase) == frase, f"questa resta com'è: {str(frase)[:80]}", S.senza_consegna(frase))
# La consegna in un file che ha già, o sul desktop (30/12/2026)
for frase, resta in (("trova l'indirizzo e il telefono della Questura di Lecce e mettili nel file contatti.txt", "trova l'indirizzo e il telefono della Questura di Lecce"), ("cerca chi ha vinto il Giro d'Italia 2026 e scrivilo sul desktop", "cerca chi ha vinto il Giro d'Italia 2026"),
                     ("trova una casa in vendita a Lecce e scrivila nel file case", "trova una casa in vendita a Lecce"), ("vorrei un foglio sul desktop con gli orari dei treni da Lecce a Bari", "gli orari dei treni da Lecce a Bari"),
                     ("trova la fattura di Verdolini e mettila nel foglio Spese", "trova la fattura di Verdolini e mettila nel foglio Spese"), ("come si aggiunge una riga e si scrive nel file excel?", "come si aggiunge una riga e si scrive nel file excel?")):
    ver(S.senza_consegna(frase) == resta, f"la consegna in un file che ha: {frase[:80]}", S.senza_consegna(frase))
for frase, resta in (("scrivimi in Word la disdetta della palestra", "scrivimi in Word la disdetta della palestra"), ("fammi un foglio Excel con la ditta e il prezzo di tutti", "fammi un foglio Excel con la ditta e il prezzo di tutti"),
                     ("fammi una tabella con i tre musei più belli di Torino e gli orari", "i tre musei più belli di Torino e gli orari"), ("cerca le tre spiagge più belle del Salento e salvami un file di testo", "cerca le tre spiagge più belle del Salento")):
    ver(S.quello_che_cerca(frase) == resta, f"che cosa cercare da sé: {frase[:80]}", S.quello_che_cerca(frase))
# Il nome di un file suo non esce da Jack; quello di un file di tutti si', e gli indirizzi anche
for frase in ("cerca nel file contratto.docx quando scade", "cerca nel file contratto quando scade", "leggi preventivo.pdf e dimmi il totale", "quante righe ha dati.csv?", "In listino.xlsx aumenta tutti i prezzi del 10%", "guarda nel foglio Spese quanto ho speso", "what is the total of invoice.pdf?", "apri il file bilancio"):
    ver(S.delle_sue_cose(frase), f"un file suo: {frase}")
    ver(DC.cosa_cercare(frase) is None and not DC.domanda_da_cercare(frase), f"e l'app non lo cerca: {frase}", DC.cosa_cercare(frase))
for frase in ("a cosa serve il file robots.txt?", "cos'è il file hosts?", "come si apre un file .pdf?", "effetti nel foglio illustrativo della tachipirina", "https://www.comune.lecce.it/bandi/bando%20concorso.pdf", "bando sul sito www.comune.lecce.it/bando.pdf", "documento unico di programmazione del Comune di Lecce",
              "che differenza c'è tra un file pdf e un word?", "dove butto il foglio rosa vecchio?", "programma per aprire file dwg gratis"):
    ver(not S.delle_sue_cose(frase), f"questa si può cercare: {frase}")
# Le sue cartelle: «Nei Documenti c'è la cartella Mostra…» finiva in una ricerca, coi nomi dentro (30/12/2026)
for frase in ("Nei Documenti c'è la cartella Mostra, e dentro Cartellini: correggi il cartellino del quadro 50 x 70, l'anno è 1962", "in Documenti c'è la cartella Mostra, rinominala Mostra 2027", "C'è una cartella Mostra nei Documenti: correggi il prezzo del catalogo",
              "nei documenti c'è una cartella mostra, dentro ci sono i cartellini: quanti sono?", "Nei Download c'è il file Preventivo, quanto costa il tetto?", "fra i Documenti ho la cartella Fatture: qual è la più alta?", "dentro Documenti c'è la sottocartella Lecce, che orari ci sono?",
              "in my Documents there is a folder called Exhibition, how many labels are there?", "Sul Desktop c'è la cartella Verdolini: quanti file ci sono?", "Nelle Immagini c'è la cartella Lecce, quante foto sono?"):
    ver(S.delle_sue_cose(frase) and DC.cosa_cercare(frase) is None, f"una cartella sua non va a nessun motore: {frase[:80]}", DC.cosa_cercare(frase))
for frase in ("quali documenti servono per la carta d'identità?", "nei documenti per il rinnovo della patente serve la foto?", "che mostra c'è a Milano questo weekend?", "quando scade la cartella esattoriale?", "nei documenti per il mutuo ci va la busta paga?", "dove trovo i documenti della mostra di Caravaggio a Milano?",
              "nei documenti dell'INPS c'è la cartella esattoriale?", "in quali documenti sta scritta la cartella clinica?"):
    ver(not S.delle_sue_cose(frase), f"questa non parla di una cartella sua: {frase}")
ver(DC.cosa_cercare("trova l'indirizzo e il telefono della Questura di Lecce e mettili nel file contatti.txt").testo == "indirizzo e il telefono della Questura di Lecce", "si cerca la Questura, e il file resta qui")
ver(smista.al_motore("le tre spiagge più belle del Salento e salvami un file di testo sul desktop", "cerca le tre spiagge più belle del Salento e salvami un file di testo sul desktop") == "le tre spiagge più belle del Salento", "da tutte le strade")
ver(DC.domanda_da_cercare("quanto costa spedire un pacco in Francia?") and not DC.domanda_da_cercare("dov'è il mio pacco?"), "spedire un pacco è una domanda da cercare, dov'è il suo no")

print(f"{bene}/{bene + male}")
sys.exit(1 if male else 0)
