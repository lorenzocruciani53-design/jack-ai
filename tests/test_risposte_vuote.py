"""Le risposte senza niente dentro (lo_fa_jack.vuota, mai_cercato.py), 30/12/2026: «puoi trovarlo su Amazon», «ti conviene controllare il sito ufficiale», «non posso cercare per te». In chat passavano com'erano, anche coi
risultati della ricerca gia' davanti all'AI: adesso la ricerca la fa l'app, e la risposta si riscrive. Una risposta corta ma vera («No, non ci sono treni diretti», «È chiusa oggi», «Lo vedi su DAZN») resta com'e'. Senza rete e senza AI vere."""
import sys
import time

sys.path.insert(0, ".")
from richiesta_intera import CERCATE, FATTI, Sito, esiti, in_chat, jack, ver  # noqa: E402
from app import lo_fa_jack as L, mai_cercato as M  # noqa: E402

BUONE = """che orari fa la biblioteca di Lecce? => La biblioteca di Lecce di solito è aperta dalle 9 alle 19. Controlla il sito ufficiale per le festività.
la biblioteca di Lecce è aperta la domenica? => Sì, è aperta anche di domenica.
la biblioteca di Lecce è aperta oggi? => È chiusa oggi.
la biblioteca di Lecce è aperta oggi? => No. Controlla il sito ufficiale per i prossimi giorni.
ci sono treni diretti da Lecce a Matera? => No, non ci sono treni diretti. Puoi controllare su Trenitalia.
trovami un frullatore sotto i 50 euro => Il Moulinex LM1 lo trovi su Amazon.
trovami un frullatore sotto i 50 euro => Moulinex LM1 è un buon modello: lo trovi su Amazon.
dove fanno vedere Bologna Inter? => Puoi vederla su DAZN.
su che canale è la partita stasera? => Su Rai 1.
trovami una trattoria a Lecce => Ti consiglio la Trattoria Verdolini, in via Roma.
trovami un treno per Roma domani => Da che città parti?
trovami un treno per Roma domani => Certo! Da quale città vuoi partire?
dove si compra il biglietto del bus a Lecce? => Puoi comprarlo nelle tabaccherie.
dove si compra il biglietto del bus a Lecce? => Lo trovi nelle edicole e nelle tabaccherie.
come cambio la password di Netflix? => Vai su Impostazioni e scegli Sicurezza.
devo fare la domanda di maternità => Vai sul sito dell'INPS, entra con lo SPID e apri la sezione Domande.
puoi cercare online? => Certo! Che cosa vuoi che cerchi?
puoi cercare su internet? => Certo, posso cercare online. Dimmi cosa ti serve.
sai cercare i prezzi? => Sì, posso cercare i prezzi online. Dimmi che cosa vuoi comprare e lo cerco.
mi aiuti a cercare una cosa? => Certo! Cosa stai cercando?
cerca => Cosa vuoi che cerchi?
che siti mi consigli per comprare vestiti usati? => Puoi trovarli su Vinted, Subito ed eBay.
dove posso trovare vestiti usati? => Su Vinted e Subito ne trovi tanti.
quali negozi vendono frullatori a Lecce? => Li trovi da Euronics, Unieuro e MediaWorld.
qual è la capitale della Francia? => Parigi.
il Colosseo è gratis la prima domenica del mese? => Sì, l'ingresso è gratuito. Ti conviene prenotare sul sito ufficiale.
quanto dura il volo da Roma a New York? => Circa nove ore. Puoi verificare su Google Flights.
trovami un idraulico a Lecce => Idraulica Verdolini è la migliore: guarda le recensioni su Google.
chi ha vinto Sanremo? => Ha vinto Olly con «Balorda nostalgia».
trovami una ricetta per la carbonara => Fai rosolare il guanciale, poi manteca con uova e pecorino.
grazie => Prego! Se ti serve altro dimmelo.
mi trovi un sinonimo di bello? => Incantevole, splendido, meraviglioso.
trovami un film da vedere stasera => Ti consiglio Interstellar, lo trovi su Netflix.
trovami un film da vedere stasera => Preferisci una commedia o un thriller?
hanno trovato il colpevole? => Sì, l'uomo è stato arrestato ieri. Puoi leggere i dettagli su Ansa.
la farmacia Verdolini fa i tamponi? => Sì, su appuntamento. Puoi controllare gli orari sul sito.
qual è il sito del comune di Lecce? => Il sito ufficiale è quello del Comune: comune.lecce.it.
come si chiama la canzone che fa la la la? => Potrebbe essere «Verdolina». Puoi cercarla su YouTube.
trovami un dentista a Lecce aperto il sabato => Lo Studio Verdolini riceve anche di sabato. Ti conviene telefonare.
trovami un barbiere a Lecce => Quello in centro, vicino al teatro, è molto apprezzato. Dai un'occhiata su Google Maps.
il museo egizio è gratis per gli under 18? => Sì.
ci sono voli diretti Bari Tokyo? => Non ci sono voli diretti. Puoi confrontare gli scali su Skyscanner.
trovami un parrucchiere aperto il lunedì a Lecce => Quasi tutti i parrucchieri chiudono il lunedì, ma quello di via Roma è aperto. Controlla su Google Maps.
quando esce il nuovo iPhone? => Di solito a settembre. Puoi verificare sul sito della Apple.
trovami un regalo per mia madre => Una sciarpa di lana, un libro di cucina o una pianta. Li trovi su Amazon.
che film danno stasera al cinema? => In quale città?
trovami un corso di inglese gratis => Duolingo e Memrise hanno corsi gratuiti. Puoi provarli dal sito.
Is the museum open on Monday? => No, it's closed on Monday. Check the website for holidays."""
PIGRE = """trovami un frullatore sotto i 50 euro => Ecco dove puoi cercare:↵- **Amazon**: ampia scelta di modelli↵- **eBay**: anche usato↵- **MediaWorld**: ritiro in negozio
trovami un frullatore sotto i 50 euro => Certo! Ecco alcuni siti dove trovare un frullatore sotto i 50 euro:↵1. Amazon↵2. eBay↵3. Unieuro
trovami un frullatore sotto i 50 euro => Puoi trovare diversi modelli su Amazon, eBay e MediaWorld. I prezzi cambiano spesso, quindi ti consiglio di controllare online.
che orari fa la biblioteca di Lecce? => Non ho accesso a internet in tempo reale. Ti consiglio di consultare il sito ufficiale della biblioteca.
che orari fa la biblioteca di Lecce? => Gli orari possono variare: ti conviene verificare sul sito ufficiale.
che orari fa la biblioteca di Lecce? => Non posso fornirti informazioni aggiornate. Controlla il sito della biblioteca o Google Maps.
trovami un idraulico a Lecce => Per trovare un idraulico a Lecce puoi cercare su Google Maps o su PagineGialle.
trovami un idraulico a Lecce => Ti consiglio di guardare su ProntoPro o PagineGialle: trovi le recensioni.
trovami un idraulico a Lecce => Mi dispiace, non riesco a cercare online. Prova su Google Maps.
trovami un volo per Parigi a febbraio => Ti consiglio di cercare su Skyscanner o Google Flights.
trovami un volo per Parigi a febbraio => Puoi confrontare i prezzi su Skyscanner. Se vuoi posso cercare io.
quanto costa il biglietto per gli Uffizi? => Il prezzo del biglietto lo trovi sul sito ufficiale degli Uffizi.
quanto costa il biglietto per gli Uffizi? => Ti suggerisco di verificare sul sito ufficiale, perché i prezzi possono cambiare.
trovami un concerto a Milano a febbraio => Dai un'occhiata su TicketOne: ci sono molti concerti.
find me a blender under 50 euros => You can find many blenders on Amazon.
find me a blender under 50 euros => I can't browse the internet, but you can check Amazon or eBay.
cercami un hotel a Rimini per sabato => Puoi trovarlo su Booking o Airbnb.
trovami una bici usata a Bologna => Su Subito e su Facebook Marketplace ce ne sono molte.
trovami un ristorante a Lecce => Ti consiglio TripAdvisor o TheFork per trovare un ristorante a Lecce.
che tempo fa domani a Lecce? => Ti consiglio di controllare un sito meteo.
trovami un regalo per mia madre => Puoi trovare tante idee regalo su Amazon o Etsy.
mio figlio ha 5 anni, trovami un corso di nuoto a Lecce => Ti consiglio di cercare su Google le piscine della tua zona.
quanto costa un biglietto del treno Lecce Roma? => Puoi controllare i prezzi sul sito di Trenitalia o su Italo.
dove trovo uno zaino sotto i 40 euro? => Puoi cercare su Amazon o in un negozio della tua zona.
che orari ha il supermercato Conad a Lecce? => Non dispongo di informazioni aggiornate. Ti invito a consultare il sito ufficiale.
trovami una casa in affitto a Lecce sotto i 500 euro => Guarda su Immobiliare e Idealista: ci sono molti annunci.
cercami un volo per Londra a marzo => Ti consiglio di confrontare i prezzi su Skyscanner o Kayak."""


def coppie(testo):
    return [tuple(x.replace("↵", "\n") for x in r.split(" => ")) for r in testo.split("\n")]


def stato(r, **altro):
    return {"chiesto": r, "user_message": r, "detti_prima": [], "nomi_attivi": {"ricerca_web"}, **altro}


print("== queste dicono qualcosa, e restano")
for r, a in coppie(BUONE):
    ver(not L.vuota(stato(r), a) and not M.dice(stato(r), a), f"{r} -> {a}", (L.vuota(stato(r), a), M.dice(stato(r), a)))
print("== queste non dicono niente")
for r, a in coppie(PIGRE):
    ver(L.vuota(stato(r), a) and M.dice(stato(r), a), f"{r} -> {a}", (L.vuota(stato(r), a), M.dice(stato(r), a)))

print("== la nota e' quella giusta, e la ricerca porta le sue parole")
s = stato("ho rotto il frullatore, trovamene uno sotto i 50 euro")
f = M.dice(s, "Puoi trovarlo su Amazon.")
fai = M.ricerca(s)
ver(fai and fai[1]["query"] == "frullatore sotto i 50 euro", "cerca un frullatore", fai)
n = M.nota(s)
ver("guardare da solo" in n and "Avevi scritto di aver cercato" not in n, "non lo accusa di aver detto una bugia", n)
s = stato("quanto costa un volo per Parigi?")
M.dice(s, "Ho cercato: si parte da 19 euro.")
ver("Avevi scritto di aver cercato" in M.nota(s), "e a chi racconta di aver cercato dice l'altra cosa", M.nota(s))
s = stato("trovami un frullatore sotto i 50 euro")
M.dice(s, "Puoi trovarlo su Amazon.")
ver("lo cerchi tu" in M.nota(s, "Puoi trovarlo su Amazon."), "anche quando la ricerca la scrive l'AI", M.nota(s, "x"))

print("== richieste intere, in chat")
OK = "Ecco: Verdolini 500 a 29,90 euro, da Casa Verdolini in via Roma."
for r in ("trovami un frullatore sotto i 50 euro", "ho rotto il frullatore, trovamene uno sotto i 50 euro", "che orari fa la biblioteca di Lecce?", "trovami un idraulico a Lecce", "quanto costa il biglietto per gli Uffizi?"):
    for p in ("Puoi cercare su Amazon o in un negozio della tua zona.", "Puoi trovarlo su Amazon.", "Ti conviene controllare il sito ufficiale.", "Mi dispiace, non posso cercare per te.", "Ne trovi molti nei negozi come Euronics, Unieuro e MediaWorld.", "Certo! Dimmi se preferisci un modello particolare e te lo cerco."):
        x, _v = in_chat([], r, p, trovato="Verdolini 500, 29,90 euro, da Casa Verdolini in via Roma.", poi=OK)
        ver("29,90" in x["reply"] and CERCATE, f"{r} -> {p}", (x["reply"], CERCATE))
    x, _v = in_chat([], r, [("ricerca_web", {"query": r})], "Puoi trovarlo su Amazon.", trovato="Verdolini 500, 29,90 euro, da Casa Verdolini in via Roma.", poi=OK)
    ver("29,90" in x["reply"], f"anche dopo aver cercato lei: {r}", x["reply"])
x, v = in_chat([], "trovami un idraulico a Lecce", *["Puoi trovarlo su Google Maps."] * 9, trovato="Idraulica Verdolini, via Roma 3, Lecce.", poi="Puoi trovarlo su Google Maps.")
ver(len(v) <= 5 and x["reply"].strip(), "un'AI che non sa dire altro non gira a vuoto", (len(v), x["reply"]))
x, v = in_chat([], "trovami un idraulico a Lecce", "Puoi trovarlo su Google Maps.", trovato="", poi="Non ho trovato niente.")
ver(len(v) <= 4 and x["reply"].strip(), "e se il web tace si ferma", (len(v), x["reply"]))

print("== in Jack Code: apre lui il negozio")
FATTI.clear()
x, v = jack(Sito(), "trovami un frullatore sotto i 50 euro", "Puoi trovarlo su Amazon.", "Ecco quello che ho trovato.")
ver(any("amazon.it/s?k=frullatore" in str(f) for f in FATTI), "apre Amazon coi frullatori sotto i 50 euro", FATTI)

print("== testi enormi")
da = time.perf_counter()
for x in ("puoi trovarlo su Amazon " * 60, "Amazon: " * 180, "non posso " * 150, "su Google " * 150, "Ecco " * 290, "a" * 1490, "- Amazon\n" * 150, "Puoi " * 290, "1. " * 480, "non " * 370, "dai un'occhiata " * 90, "?" * 1400, "ce ne sono " * 130):
    for r in ("trovami un frullatore", "trovami " * 300):
        L.vuota(stato(r), x), M.dice(stato(r), x)
ver(time.perf_counter() - da < 5, "veloce", round(time.perf_counter() - da, 2))
print(f"{sum(esiti)}/{len(esiti)}")
sys.exit(not all(esiti))
