"""Le parole che l'app scrive al motore di ricerca quando la ricerca la fa lei (30/12/2026).
«Organizzo una festa per 30 persone, trovami una sala a Lecce» finiva al motore come «organizzo una festa per 30 persone», «uno zaino di Spiderman per mio figlio» come «zaino figlio»: si trovava altro, e nessuno se ne accorgeva.
Uso: python test_parole_da_cercare.py"""
import richiesta_intera as RI
from richiesta_intera import R, esci, esiti, in_chat, oggi_e, ver
from app import cerco_ancora as A, lo_fa_jack as L, mai_cercato as M, smista

oggi_e(2026, 12, 30)


def cerca(t: str) -> str:
    s = {"chiesto": t, "user_message": t, "detti_prima": [], "messages": [{"role": "user", "content": t}], "nomi_attivi": {"ricerca_web"}, "azienda": (False, set())}
    return (M.ricerca(s, comunque=True) or ("", {"query": ""}))[1]["query"]


print("== prima racconta, poi chiede: ci deve stare quello che chiede (e non chi e' della sua famiglia, se non serve)")
RACCONTA = """mia madre vorrebbe andare a Parigi, trovami un volo | volo parigi | madre
mia figlia vuole un cane, dove lo trovo? | cane |
la mia ragazza vuole andare al mare, che spiagge ci sono vicino a Lecce? | spiagge lecce | ragazza
i miei genitori vengono a Bologna, trovami un hotel per due notti | hotel bologna | genitori
mio nonno non sente bene, trovami un apparecchio acustico | apparecchio acustico |
mio fratello si sposa a giugno, trovami un vestito da testimone | vestito testimone |
abbiamo ospiti sabato, trovami una ricetta per 8 persone col pesce | ricetta 8 pesce |
il mio capo mi manda a Milano martedì, che treni ci sono da Bologna? | treni bologna milano |
la macchina non parte, chi la ripara a Bari di domenica? | ripara bari domenica |
mi hanno rubato la bici, dove faccio la denuncia a Lecce? | denuncia lecce |
sto imparando il tedesco, trovami un corso a Bologna | corso bologna tedesco |
mi sono trasferito a Bari, come cambio residenza? | residenza bari |
vado in Giappone a maggio, serve il visto? | visto giappone |
stasera viene a cena mia suocera, trovami un ristorante di pesce a Bari | ristorante pesce bari | suocera
devo dipingere una stanza di 20 metri quadri, quanta vernice serve? | vernice 20 stanza |
la lavastoviglie Bosch lampeggia E15, che vuol dire? | lavastoviglie bosch e15 |
voglio aprire la partita iva, quanto costa il commercialista? | partita iva commercialista |
mi piace la musica jazz, che concerti ci sono a Bologna a gennaio? | concerti bologna gennaio jazz |
domenica porto i bambini al museo, quanto costa il MUSE di Trento? | muse trento |
ho 4 giorni di ferie, dove vado a febbraio con 300 euro? | febbraio 300 |
sono in ritardo, a che ora parte l'ultimo treno da Bari per Lecce? | treno bari lecce |
vorrei imparare a nuotare, che piscine ci sono a Lecce? | piscine lecce nuot |
lavoro a Bologna e abito a Modena, quanto costa l'abbonamento del treno? | abbonamento treno bologna modena |
il telefono si scarica subito, quanto costa cambiare la batteria di un iPhone 12? | batteria iphone 12 |
abbiamo un cucciolo di labrador, che crocchette sono migliori? | crocchette labrador cucciolo |
mia nonna ha compiuto 100 anni, che regalo le faccio? | regalo nonna 100 |
organizzo una festa per 30 persone, trovami una sala a Lecce | sala lecce 30 festa |
mi trasferisco a Madrid, com'è il costo della vita? | madrid costo vita |
siamo in quattro e vogliamo sciare, quanto costa lo skipass a Cortina? | skipass cortina |
cerco lavoro come cuoco, che annunci ci sono a Bari? | cuoco bari annunci |
guardo la partita stasera, su che canale danno Lecce Bari? | canale lecce bari |
ho perso il portafoglio a Bologna, dov'è l'ufficio oggetti smarriti? | oggetti smarriti bologna |
parto da Bari, trovami un traghetto per la Grecia ad agosto | traghetto grecia bari agosto |
sono allergico alle noci, trovami una torta a Lecce | torta lecce noci |
my son loves dinosaurs, find a museum in Milan | museum milan dinosaurs |
ma voiture est en panne, trouve un garage à Lyon | garage lyon |
corro tutti i giorni, trovami delle scarpe da running sotto i 100 euro | scarpe running 100 | giorni
leggo molti gialli, consigliami un libro nuovo | libro gialli | leggo
faccio il muratore, che scarpe antinfortunistiche mi consigli? | muratore scarpe antinfortunistiche |
stasera cucino il risotto, quanto brodo serve per 4 persone? | risotto brodo 4 persone | dicembre
uso Windows 11, come tolgo OneDrive? | windows 11 onedrive |
mangio senza glutine, che pizzerie ci sono a Bologna? | senza glutine pizzerie bologna |
concerti a Milano a febbraio, quanto costano i biglietti? | concerti milano febbraio 2027 biglietti prezzo |
un telefono sotto i 300 euro, quale ha la batteria migliore? | telefono 300 batteria |
un regalo per mia nonna, che mi consigli? | regalo nonna | consigli
volo per Parigi a febbraio, che compagnie ci sono da Bari? | volo parigi febbraio 2027 compagnie bari |"""
for riga in RACCONTA.split("\n"):
    t, ci, non_ci = [x.strip() for x in riga.split("|")]
    q = L._liscio(cerca(t))
    ver(all(p in q for p in ci.split()) and not any(p in q for p in non_ci.split()), f"«{t}»", q)
    if not {"2027", "prezzo"} & set(ci.split()) and not {"consigli", "giorni", "leggo", "dicembre"} & set(non_ci.split()):   # quelle che si dicono all'AI: tutte le parole dell'utente, senza l'anno e il dato in fondo
        q = L._liscio(L._per_cercare({"chiesto": t, "user_message": t, "messages": [{"role": "user", "content": t}], "detti_prima": []}))
        ver(all(p in q for p in ci.split()) and not any(p in q for p in non_ci.split()), f"nella nota: «{t}»", q)

print("== quello che precisa dopo la virgola resta, i favori no")
for t, attesa in (("trovami un hotel a Rimini, con piscina", "hotel a Rimini con piscina"), ("trovami un hotel a Rimini, che abbia la piscina", "hotel a Rimini piscina"), ("trovami un hotel a Rimini, e mandami il link", "hotel a Rimini"), ("trovami un hotel a Rimini, vicino al mare, massimo 80 euro", "hotel a Rimini massimo 80 euro vicino al mare"),
                  ("trovami un ristorante a Bologna, che accetti i cani", "ristorante a Bologna cani"), ("cerco una bici, usata, a Milano, massimo 150 euro", "bici massimo 150 euro usata Milano"), ("trovami un appartamento a Roma, per 4 persone, con parcheggio, dal 3 al 6 gennaio", "appartamento a Roma per 4 persone con parcheggio dal 3 al 6 gennaio 2027"),
                  ("trovami un regalo per mio padre, e poi scrivi un biglietto", "regalo padre"), ("trovami una palestra a Lecce, possibilmente con piscina", "palestra a Lecce con piscina"), ("trovami una casa in affitto a Lecce, senza agenzia", "casa in affitto a Lecce senza agenzia"), ("trovami scarpe da running, numero 42, sotto i 100 euro", "scarpe da running sotto i 100 euro numero 42"),
                  ("trovami un frigorifero, colore nero, classe A", "frigorifero colore nero classe A"), ("trovami un film da vedere stasera, che ne dici?", "film da vedere stasera 30 dicembre 2026"), ("cerco un hotel a Rimini, che treni ci sono da Bologna?", "hotel a Rimini"), ("trovami un idraulico a Lecce, grazie mille", "idraulico a Lecce"), ("trovami un idraulico a Lecce, per favore", "idraulico a Lecce")):
    ver(cerca(t) == attesa, f"«{t}» -> «{attesa}»", cerca(t))

for t, attesa in (("trovami un avvocato a Lecce, per la separazione da Fulvio Verdolini", "avvocato a Lecce"), ("trovami un medico a Bari, problema di emorroidi", "medico a Bari"), ("trovami un hotel a Rimini, amante segreta", "hotel a Rimini"), ("trovami un hotel a Rimini, senza dirlo a mia moglie", "hotel a Rimini"),
                  ("trovami una casa a Bari, stipendio 1.200 euro", "casa a Bari"), ("trovami un ristorante a Lecce, compleanno di Fulvio", "ristorante a Lecce"), ("trovami un parrucchiere a Bari, vicino a via Verdolini 12", "parrucchiere a Bari"), ("trovami un corriere per Milano, pacco per Fulvio Verdolini, via Roma 3", "corriere per Milano"),
                  ("trovami una clinica a Milano, tumore al seno", "clinica a Milano"), ("trovami un ginecologo a Lecce, incinta di tre mesi", "ginecologo a Lecce")):
    ver(cerca(t) == attesa, f"i fatti suoi l'app non li aggiunge: «{t}»", cerca(t))
for t in ("chiamo Fulvio Verdolini ogni sera, che tariffa mi conviene?", "scrivo a Ines Verdolini da mesi, che fiori le mando a Lecce?", "convivo con Fulvio Verdolini, quanto costa il matrimonio in comune?", "i miei genitori Ines e Fulvio vengono a Bologna, trovami un hotel", "stasera viene a cena Fulvio Verdolini, trovami un ristorante di pesce a Bari",
          "organizzo il compleanno di Fulvio Verdolini, trovami una sala a Lecce", "mi trasferisco a Madrid con Ines Verdolini, com'è il costo della vita?", "il mio codice fiscale è VRDGPR80A01H501X, quanto costa rifare la tessera?", "la mia carta è scaduta, 5333 1710 0000 1234, come la rinnovo?", "abito in via Verdolini 12 a Lecce, che pizzerie ci sono vicino?"):
    q = L._liscio(cerca(t))
    ver(not any(w in q for w in ("fulvio", "ines", "verdolini", "vrdgpr", "5333")), f"nomi e codici restano a casa: «{t}»", q)

print("== le marche e i personaggi non sono nomi di persone che conosce; le persone restano a casa")
for t, ci in (("mia moglie vuole una borsa di Gucci, quanto costa?", "gucci borsa"), ("mia moglie vuole un profumo di Dior, trovamelo", "dior profumo"), ("mio figlio vuole le scarpe della Nike, quanto costano?", "nike scarpe"), ("trovami uno zaino di Spiderman per mio figlio", "spiderman zaino"), ("trovami un costume di Elsa di Frozen per mia figlia", "frozen costume"),
              ("mia figlia vuole la casa di Barbie, trovamela sotto i 50 euro", "barbie casa 50"), ("mio nipote vuole la maglia dell'Inter, trovamela", "inter maglia"), ("trova un bracciale di Pandora per mia sorella", "pandora bracciale"), ("regalo per mia madre: un profumo di Chanel, dove costa meno?", "chanel profumo"), ("mia madre vuole un vaso di Thun, trovamelo", "thun vaso"),
              ("trovami la serie di Harry Potter per mia figlia", "potter serie"), ("mia figlia vuole andare al concerto di Sfera Ebbasta, trova i biglietti", "ebbasta concerto biglietti")):
    ver(all(p in L._liscio(cerca(t)) for p in ci.split()), f"«{t}»", cerca(t))
for t, nome in (("mia moglie vuole la borsa di Ginevra Verdolini, quanto costa?", "verdolini"), ("mio cognato Gaspare Verdolini vuole una moto, trovagliene una", "verdolini"), ("il mio capo Alessi vuole un caffè buono, dove lo trovo a Lecce?", "alessi"), ("la mia collega Potter cerca casa a Bologna, trovagliela", "potter")):
    ver(nome not in L._liscio(cerca(t)), f"il nome non esce: «{t}»", cerca(t))
print("== dette senza virgola, o con una parola che sembrava una confessione: la ricerca parte, e con le parole giuste (30/12/2026)")
for riga in """ho il ginocchio gonfio che ortopedico c'è a Lecce | ortopedico lecce
mia figlia vuole fare danza che scuole ci sono a Taranto | danza scuole taranto
ho comprato una stufa a pellet che incentivi ci sono | incentivi pellet
ho perso il lavoro che corsi gratuiti ci sono a Bari | corsi gratuiti bari
sono sieropositivo che ristoranti ci sono a Lecce | ristoranti lecce
un picchio mi buca la casetta di legno, che repellente compro? | picchio repellente
che pena c'è per l'abuso d'ufficio oggi? | pena abuso ufficio
l'abuso di alcol che danni fa al fegato? | alcol fegato
abito a Bari sai se domani è festa patronale | bari festa patronale
vivo a lecce mi sai dire dove butto il divano | lecce divano""".split("\n"):
    t, ci = (x.strip() for x in riga.split(" | "))
    ver(all(p in L._liscio(cerca(t)) for p in ci.split()) and "sieropositiv" not in L._liscio(cerca(t)), f"«{t}»", cerca(t))
for t, no in (("picchio mio figlio quando mi arrabbio, che centri di aiuto ci sono a Lecce?", "picchi"), ("ho picchiato mia moglie, che avvocato c'è a Lecce?", "picchi")):   # queste si', confessano: la confessione non esce mai
    ver(no not in L._liscio(cerca(t)), f"la confessione resta qui: «{t}»", cerca(t))
ver("alessi" in smista._MARCHE and not smista._MARCHE & (smista.conoscenti.NOMI | smista.conoscenti.COGNOMI) and not smista._MARCHE & smista._SI_PUO, "nessuna marca dell'elenco e' un nome o un cognome comune")

print("== un telefono non e' un numero di telefono")
TELEFONO = A._DATI[3].chiede
for t in """trovami tre telefoni sotto i 300 euro
consigliami un telefono con una buona fotocamera
quale telefono compro per mia nonna?
mi serve un cellulare economico
quanto costa cambiare la batteria del telefono?
trova una cover per il mio cellulare
trovami un telefono usato a Milano
i migliori telefoni del 2026
il mio telefono non si accende, chi lo ripara a Lecce?
cerco un telefono nuovo
confronta due telefoni da 200 euro
quale cellulare dura di più?""".split("\n"):
    ver(not TELEFONO.search(L._liscio(t)), f"vuole l'apparecchio: «{t}»")
for t in """dammi il telefono del comune di Lecce
qual è il numero di telefono dell'ufficio postale?
un idraulico a Lecce col telefono
trova tre dentisti a Bari con indirizzo e telefono
mi dai il numero?
telefono e orari della farmacia comunale
il telefono della guardia medica di Lecce
un dentista a Bari, con il numero di cellulare
trova i contatti di tre idraulici
numero di telefono di un veterinario aperto adesso
mi serve il telefono dell'assistenza Verdolini
phone number of a dentist in Rome""".split("\n"):
    ver(TELEFONO.search(L._liscio(t)), f"vuole un numero: «{t}»")
ELENCO = "Ecco tre telefoni:\n- Telefono Verdolini Uno: 279 €\n- Telefono Verdolini Due: 249 €\n- Telefono Verdolini Tre: 199 €"
RI.CERCATE.clear()
r, volte = in_chat([], "trovami tre telefoni sotto i 300 euro", [("ricerca_web", {"query": "telefoni sotto 300 euro"})], ELENCO, "NON DOVEVA RIFARLA", trovato=ELENCO, poi="NON DOVEVA RIFARLA")
ver("RIFARLA" not in r["reply"] and len(RI.CERCATE) <= 2, "tre telefoni coi prezzi: nessuna ricerca dei loro «numeri»", (r["reply"][:120], RI.CERCATE))

esci()
