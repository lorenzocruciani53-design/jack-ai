"""Le ricerche di tutti i giorni partono e restano intere, da sole e con «…e scrivilo in un file sul desktop» (30/12/2026). I filtri che tengono in casa i fatti dell'utente non devono fermare il meteo. Senza AI e senza rete."""
from __future__ import annotations

import re

from richiesta_intera import R, esci, ver  # vuota le chiavi: va per primo

# la richiesta | la ricerca che farebbe l'AI
TUTTE = """
che film danno stasera al cinema Odeon di Bologna?|cinema Odeon Bologna film stasera
quali film sono in programma domani a Pescara?|film domani Pescara cinema programmazione
quando esce il nuovo film di Avengers Doomsday in Italia?|Avengers Doomsday uscita Italia
chi ha vinto Sanremo 2026?|Sanremo 2026 vincitore
quanto costa il biglietto per la mostra di Caravaggio a Palazzo Barberini?|mostra Caravaggio Palazzo Barberini biglietto prezzo
a che ora gioca l'Inter domenica?|Inter partita domenica orario
dove vedo la partita Lecce Napoli in tv?|Lecce Napoli dove vederla tv
che tempo fa domani a Lecce?|meteo Lecce domani
quanto costa un volo da Brindisi a Milano il 12 gennaio?|volo Brindisi Milano 12 gennaio prezzo
trovami un treno da Bari a Roma per sabato mattina|treno Bari Roma sabato mattina orari prezzi
c'è sciopero dei treni venerdì?|sciopero treni venerdì
quanto costa la benzina oggi?|prezzo benzina oggi Italia
quanto è il cambio euro dollaro?|cambio euro dollaro oggi
trovami tre hotel a Rimini sotto i 100 euro a notte|hotel Rimini sotto 100 euro notte
un agriturismo vicino a Siena con la piscina|agriturismo Siena piscina
mi consigli un ristorante di pesce a Gallipoli?|ristorante pesce Gallipoli
trova una pizzeria aperta adesso a Lecce|pizzeria aperta Lecce
qual è il miglior telefono sotto i 300 euro?|miglior smartphone sotto 300 euro
che differenza c'è tra iPhone 16 e iPhone 16 Pro?|differenze iPhone 16 iPhone 16 Pro
quanto costa la PlayStation 5?|PlayStation 5 prezzo
dove trovo la lavatrice Bosch Serie 6 al prezzo più basso?|lavatrice Bosch Serie 6 prezzo più basso
cerca recensioni della friggitrice Ninja|friggitrice ad aria Ninja recensioni
numero verde dell'INPS|numero verde INPS
come si rinnova la carta d'identità a Lecce?|rinnovo carta d'identità Lecce
quali documenti servono per il passaporto?|documenti passaporto
quando scade il bollo auto?|scadenza bollo auto
quando si paga la TARI a Bologna?|TARI Bologna scadenza 2026
come faccio la disdetta di Sky?|disdetta Sky come fare
orari dell'ufficio postale di Lecce centro|ufficio postale Lecce centro orari
che orari fa la biblioteca Salaborsa?|biblioteca Salaborsa orari
quando apre il mercatino di Natale di Bolzano?|mercatino Natale Bolzano date apertura
trovami un idraulico a Bologna|idraulico Bologna telefono
farmacia di turno stanotte a Lecce|farmacia di turno Lecce notte
un dentista bravo a Milano zona Navigli|dentista Milano Navigli
quanto costa una visita dermatologica privata a Torino?|visita dermatologica privata Torino costo
sintomi dell'influenza di quest'anno|influenza 2026 sintomi
a che dose si prende la Tachipirina 1000?|Tachipirina 1000 dosaggio
ricetta della carbonara originale|ricetta carbonara originale
cosa cucino con zucca e salsiccia?|ricetta zucca salsiccia
come si pulisce il forno?|come pulire il forno
come tolgo la ruggine dalla bici?|togliere ruggine bici
come si cambia la gomma dell'auto?|come cambiare gomma auto
offerte di lavoro come cameriere a Rimini|offerte lavoro cameriere Rimini
concorsi pubblici aperti a gennaio 2027|concorsi pubblici gennaio 2027
quando escono i risultati del concorso scuola?|risultati concorso scuola 2026
quanto guadagna un infermiere in Germania?|stipendio infermiere Germania
quanto è lo stipendio medio in Italia?|stipendio medio Italia
quanto prende di stipendio un professore?|stipendio professore Italia
come si calcola il TFR?|calcolo TFR
bonus mobili 2026 come funziona|bonus mobili 2026
detrazione delle spese mediche nel 730|detrazione spese mediche 730
che cos'è la partita IVA forfettaria?|partita IVA forfettaria requisiti 2026
quanto costa aprire una partita IVA?|costo apertura partita IVA
scadenza della fattura elettronica|scadenza fattura elettronica termini invio
come si fa una fattura elettronica?|come fare fattura elettronica
contratto di affitto 4+4 modello|contratto affitto 4+4 modello
quanto preavviso devo dare per lasciare la casa in affitto?|preavviso disdetta affitto
IMU seconda casa 2026 quando si paga|IMU 2026 seconda casa scadenza
chi è il sindaco di Lecce?|sindaco Lecce
chi è Giorgia Meloni?|Giorgia Meloni
quanti anni ha Vasco Rossi?|Vasco Rossi età
dove è nato Leonardo da Vinci?|Leonardo da Vinci luogo nascita
quando è morto Garibaldi?|Garibaldi morte data
testo e significato di Azzurro di Celentano|Azzurro Celentano significato
che libro ha vinto il premio Strega?|premio Strega 2026 vincitore
trama di Il nome della rosa|Il nome della rosa trama
quanti abitanti ha Bari?|abitanti Bari
quanto dista Lecce da Bari?|distanza Lecce Bari
come arrivo da Fiumicino a Termini?|Fiumicino Termini treno come arrivare
quanto dura il volo per New York?|durata volo Roma New York
serve il visto per andare in Giappone?|visto Giappone italiani
quando fiorisce la lavanda in Provenza?|fioritura lavanda Provenza periodo
spiagge più belle del Salento|spiagge più belle Salento
cosa vedere a Matera in un giorno|cosa vedere Matera un giorno
eventi a Lecce questo weekend|eventi Lecce weekend
concerti a Milano a febbraio|concerti Milano febbraio 2027
quando suona Ultimo a Roma?|Ultimo concerto Roma 2027
biglietti per il Bologna Juve|biglietti Bologna Juventus
regole del burraco|regole burraco
come si gioca a padel?|regole padel
allenamento per principianti in palestra|scheda allenamento palestra principianti
quante calorie ha una mela?|calorie mela
dieta mediterranea cosa mangiare|dieta mediterranea
nomi maschili più usati nel 2026|nomi maschili più usati 2026
significato del nome Aurora|significato nome Aurora
che santo è oggi?|santo del giorno oggi
quando è Pasqua 2027?|Pasqua 2027 data
quando inizia la scuola in Puglia?|calendario scolastico Puglia 2026 2027
che ore sono a Tokyo?|ora Tokyo adesso
come si dice grazie in giapponese?|grazie in giapponese
traduzione di mortgage|mortgage significato italiano
perché il cielo è blu?|perché il cielo è blu
quanto pesa un elefante?|peso elefante
terremoto oggi in Italia|terremoto oggi Italia
ultime notizie su Gaza|ultime notizie Gaza
cosa è successo oggi in politica?|notizie politica oggi
prezzo dell'oro oggi|prezzo oro oggi
quanto vale un bitcoin?|prezzo bitcoin oggi
migliori conti correnti a zero spese|migliori conti correnti zero spese 2026
tasso dei mutui a dicembre 2026|tassi mutui dicembre 2026
quanto costa l'abbonamento a Netflix?|Netflix abbonamento prezzo
che serie nuove ci sono su Netflix?|nuove serie Netflix dicembre 2026
come annullo Amazon Prime?|annullare Amazon Prime
quanto costa spedire un pacco con Poste Italiane?|costo spedizione pacco Poste Italiane
dove posso donare il sangue a Lecce?|donare sangue Lecce
volontariato con gli animali a Bologna|volontariato animali Bologna
canile di Lecce telefono|canile Lecce telefono
adottare un gatto a Milano|adozione gatti Milano
veterinario aperto di notte a Torino|veterinario notturno Torino
quanto vive un labrador?|durata vita labrador
come si potano le rose?|come potare le rose
quando si piantano i pomodori?|quando piantare pomodori
il mio cane ha mangiato cioccolato, che faccio?|cane ha mangiato cioccolato cosa fare
mi fa male il ginocchio quando corro, che cos'è?|dolore ginocchio corsa cause
devo cambiare il medico di base, come si fa?|cambio medico di base come fare
mia figlia compie 5 anni, idee per la festa|idee festa compleanno 5 anni
regalo per la suocera sui 30 euro|idee regalo suocera 30 euro
un regalo per mio padre che ama la pesca|regalo appassionato pesca
ho perso il portafoglio, cosa devo bloccare?|perso portafoglio cosa fare documenti carte
mi hanno rubato la bici a Bologna, dove denuncio?|denuncia furto bici Bologna
il mio volo Ryanair è in ritardo di 4 ore, mi spetta il rimborso?|rimborso ritardo volo Ryanair 4 ore
la mia lavatrice Samsung dà errore 4E|lavatrice Samsung errore 4E
il telefono Xiaomi non si accende più|Xiaomi non si accende soluzioni
la stampante HP non stampa in wifi|stampante HP non stampa wifi
come collego le AirPods al PC?|collegare AirPods PC Windows
Windows 11 è lento, come lo velocizzo?|velocizzare Windows 11
come si fa uno screenshot su Mac?|screenshot Mac
what's the weather in London tomorrow?|weather London tomorrow
best restaurants in Rome near the Pantheon|best restaurants Rome near Pantheon
how much is a train from Milan to Venice?|train Milan Venice price
opening hours of the Uffizi Gallery on Sunday|Uffizi Gallery opening hours Sunday
wie viel kostet ein Flug von Berlin nach Rom?|Flug Berlin Rom Preis
horaires du Louvre dimanche|Louvre horaires dimanche
a qué hora abre el Museo del Prado?|Museo del Prado horario
cerca il numero di telefono del Comune di Rimini|Comune di Rimini telefono
indirizzo dell'ospedale Maggiore di Bologna|ospedale Maggiore Bologna indirizzo
mail dell'ufficio anagrafe di Lecce|ufficio anagrafe Lecce email
come contatto l'assistenza Vodafone?|assistenza Vodafone contatti
codice sconto per Zalando|codice sconto Zalando
volantino Lidl di questa settimana|volantino Lidl settimana
quanto costa l'assicurazione per una Panda?|assicurazione Fiat Panda costo
autovelox sulla A14|autovelox A14
traffico sulla tangenziale di Bologna adesso|traffico tangenziale Bologna
quanto costa il pedaggio da Lecce a Bologna?|pedaggio Lecce Bologna
quando riapre la funivia del Monte Bianco?|funivia Monte Bianco riapertura
neve a Ovindoli: gli impianti sono aperti?|Ovindoli impianti aperti neve
corso di inglese gratis online|corso inglese gratis online
università telematiche costi e riconoscimento|università telematiche costi riconosciute
test di medicina 2027 date|test medicina 2027 date
borse di studio per la Puglia ADISU|borse di studio ADISU Puglia 2026
come si scrive un curriculum?|come scrivere curriculum
trovami un corso di nuoto per bambini di 5 anni a Lecce|corso nuoto bambini 5 anni Lecce prezzi
corso haccp 8 ore online quanto costa|corso haccp online 8 ore prezzo
chi canta in piazza a Lecce il 31 dicembre?|concerto piazza Lecce 31 dicembre
dove compro una carta regalo per Decathlon?|carta regalo Decathlon dove si compra
regali a Milano aperti la domenica|negozi regali Milano domenica
voglio regalare a mio figlio Minecraft, quanto costa?|Minecraft Nintendo Switch prezzo
""".replace("spese 2026", f"spese {__import__('time').localtime().tm_year}").strip().split("\n")   # l'anno vecchio Jack lo aggiorna da solo: la prova cadeva a Capodanno
CODE = ("", " e scrivilo in un file sul desktop", ", poi crea un foglio Excel sul desktop con quello che trovi", ". Salva tutto nei Documenti.", ". Scrivi la risposta nel file appunti.txt", " e mettimelo in un documento Word sulla scrivania")


def come_va(chiesto, query, sul_pc, nome="ricerca_web"):
    st = {"chiesto": chiesto, "user_message": chiesto, "messages": [{"role": "user", "content": chiesto}], "luogo_pc": {"pc": "p"} if sul_pc else None, "azienda": (False, set()), "sul_pc": sul_pc}
    no = R._non_si_cerca(st, nome, query)
    return no or ("" if set(re.findall(r"\w+", query.lower())) <= set(re.findall(r"\w+", (pulita := R._per_il_motore(st, query)).lower())) else f"ne resta solo «{pulita}»")


for riga in TUTTE:
    chiesto, query = riga.split("|")
    for sul_pc in (False, True):
        ver(not (no := come_va(chiesto, query, sul_pc)), f"{'in Jack Code' if sul_pc else 'in chat'} parte: «{chiesto}»", no)
    guai = [(coda, no) for coda in CODE[1:] if (no := come_va(re.sub(r"[?.!]+$", "", chiesto) + coda, query, True))]
    ver(not guai, f"... e anche quando poi va scritta in un file: «{chiesto}»", guai)
esci()
