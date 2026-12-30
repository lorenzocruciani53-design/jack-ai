"""La risposta arriva intera, nella lingua di chi chiede, e dice solo quello che ha letto (30/12/2026).

Dalle risposte dell'AI vera a 270 richieste nuove: la tabella dei telefoni persa perche' insieme l'AI si segnava una cosa, la cifra della TARI letta e poi buttata via, il ragionamento in inglese in cima,
«Mario Rossi» al posto del nome, «per il 10 gennaio 2025», la riga «Tel.» rimasta vuota, un messaggio per prenotare senza dire in quale ristorante."""
import datetime
import sys

sys.path[:0] = [".", ".."]
from richiesta_intera import CERCATE, esci, in_chat, ver
from app import (caselle as K, cerca_bene as C, cerco_ancora as A, come_lo_voleva as L, config, da_cercare as DC, formato as F, gia_scritta as G, giorno_giusto as GG, indirizzi as I, non_detto as ND, prezzi_letti as PL, prove_lette as PR, recapiti_inventati as RC, senza_prove as SP,
                 solo_la_cosa as S, tempo as T, testo_interno as TI, voce as V)

assert not config.SUPABASE_URL
ORA = datetime.datetime(2026, 12, 30, 19)


def stato(chiesto, *letti):
    messaggi = [{"role": "user", "content": chiesto}]
    for i, t in enumerate(letti):
        messaggi += [{"role": "assistant", "content": "", "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": "ricerca_web", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": f"c{i}", "content": t}]
    return {"user_message": chiesto, "chiesto": chiesto, "messages": messaggi, "detti_prima": [], "nomi_attivi": "ricerca_web leggi_pagina_web calcola", "normale": True, "letto_web": True, "sul_pc": False, "media": []}


print("== la risposta scritta mentre si segna una cosa non si perde")
TABELLA = "Ecco i tre migliori:\n\n| Modello | Prezzo |\n|---|---|\n| Verdolini A1 | 149 € |\n| Verdolini B2 | 179 € |\n| Verdolini C3 | 189 € |\n\nPer la batteria il più duraturo è il B2: due giorni pieni con un uso normale."
TROVATI = "- Verdolini A1 149 €, B2 179 €, C3 189 € (https://telefoni.test/)"
for quando, mosse in (("al primo colpo", ()), ("dopo una ricerca sua", ([("ricerca_web", {"query": "telefoni con buona batteria sotto 200 euro"})],))):
    r, volte = in_chat([], "mi consigli un telefono sotto i 200 euro con una buona batteria", *mosse, (TABELLA, [("ricorda_informazione", {"informazione": "cerca un telefono"})]), "Ho già risposto sopra con i tre modelli migliori.", trovato=TROVATI)
    ver("179 €" in r["reply"] and "già risposto" not in r["reply"], f"la tabella arriva, scritta {quando}", r["reply"][:300])
s = {}
G.tieni(s, {"content": TABELLA, "tool_calls": [{"function": {"name": "ricerca_web"}}]})
ver(not s, "con una ricerca insieme, la risposta la sta ancora preparando")

print("== una cifra letta non la cancella chi ricontrolla")
TARI = stato("quanto si paga di TARI a Lecce per 80 metri in due?", "Tariffe TARI. " + "Parole del regolamento. " * 90 + "Due persone, 80 metri quadri: 312,57 € l'anno. " + "Altre parole. " * 40)
ver("312,57" in PR.righe(TARI, "Per due persone e 80 metri sono 312,57 € l'anno."), "chi ricontrolla vede la riga da cui viene")
ver(PR.perde_un_dato(TARI, "Per due persone sono 312,57 € l'anno.", "L'importo non può essere calcolato: guarda sul sito del Comune."), "e una correzione che perde la cifra non vale")
ver(not PR.perde_un_dato(TARI, "Per due persone sono 312,57 € l'anno.", "Per due persone sono 312,57 € l'anno, in tre rate."), "una che la tiene sì")

print("== il ragionamento e le scuse restano dentro")
io = lambda t: [{"role": "user", "content": t}]
for chiesto, testo, via, resta in (
        ("confrontami il treno e l'aereo da Bari a Milano", "The user wants me to:\n1. Only include times that are in the texts I read\n2. Not invent times\n\nLet me structure the response properly.\n\nIn treno ci vogliono sette ore, con partenza alle 14:30 da Bari Centrale; in aereo un'ora e mezza, con due voli al giorno per Malpensa. Se conti i trasferimenti conviene l'aereo.",
         "The user", "In treno ci vogliono sette ore"),
        ("che si fa a Roma per la befana?", "**Horario**: dalle 10 alle 13 in piazza.", "", "**Horario**")):
    fuori = TI.per_una_persona(io(chiesto), testo)
    ver((not via or via not in fuori) and resta in fuori, f"«{testo[:40]}»", fuori)

TRASLOCHI = "- Verdolini traslochi: monolocale da 200 a 380 €, bilocale da 360 a 600 €. (https://verdolini.test/bari)"
UNO = "A Bari c'è **Verdolini traslochi**:\n- Monolocale: 200–380 €\n- Bilocale: 360–600 €\n- Monta-carichi: +100–300 €\n\nChiedi tre preventivi."
DUE = ("Hai ragione: ho scritto «+100–300 €» per il monta-carichi, ma quella cifra non sta in nessuna delle pagine lette. La cancello e riporto **solo i prezzi che ho davvero letto**.\n\n---\n\n"
       "### Chi fa traslochi a Bari\n- **Verdolini traslochi**, monolocale 200–380 €, bilocale 360–600 €.\n\nChiedi almeno tre preventivi e dì il piano, se c'è l'ascensore e quanti mobili hai.")
r, volte = in_chat([], "chi fa traslochi a Bari e quanto prende", [("leggi_pagina_web", {"url": "https://verdolini.test/bari"})], UNO, DUE, trovato=TRASLOCHI)
ver("ragione" not in r["reply"] and "100–300" not in r["reply"] and "Attenzione" not in r["reply"] and "360–600 €" in r["reply"], "«Hai ragione, la cancello» a chi non ha detto niente", r["reply"][:400])

print("== nella lingua di chi chiede")
for frase, lingua in (("busca un restaurante de tapas en Sevilla barato", "es"), ("busca un hotel barato en Bari", "es"), ("trouve un restaurant pas cher à Lyon", "fr"), ("suche ein günstiges Hotel in Rom", "de"), ("find a cheap hotel in Rome", "en"), ("procura um hotel barato em Bari", "pt"),
                      ("what time does the Colosseum close tomorrow?", "en"), ("i hotel a Roma in centro", ""), ("cerca un restaurant a Bari", ""), ("trovami un hotel a Bari", ""), ("metti the final countdown", "")):
    ver(V.lingua_della_domanda(frase) == lingua, f"«{frase}»: {lingua or 'italiano'}", V.lingua_della_domanda(frase))

print("== trova e scrivi: due cose, tutte e due")
D1 = "trova un ristorante di pesce a Monopoli e scrivi un messaggio per prenotare un tavolo per 4 sabato sera alle 21"
TROVATO = "- Ristorante Verdolini, pesce a Monopoli: Via Porto 12, tel. 0832 555 0112 (https://verdolini.test/monopoli)"
SOLO = "```testo\nBuongiorno, vorrei prenotare un tavolo per 4 persone per sabato 2 gennaio alle 21:00.\n\nGrazie,\n[il tuo nome]\n```"
r, volte = in_chat([], D1, SOLO, "**Ristorante Verdolini**\n- Via Porto 12, Monopoli\n- Telefono: 0832 555 0112\n\n" + SOLO, trovato=TROVATO)
ver("Ristorante Verdolini" in r["reply"] and "0832 555 0112" in r["reply"] and "```testo" in r["reply"] and len(volte) == 2, "col solo messaggio torna indietro, e arriva il ristorante", (r["reply"][:300], len(volte)))
r, volte = in_chat([], "scrivi un messaggio per prenotare un tavolo per 4 sabato sera alle 21", SOLO, "Rifatto")
ver("```testo" in r["reply"] and len(volte) == 1, "se vuole solo il messaggio, il messaggio basta", (r["reply"][:200], len(volte)))
ver("Prima quello che ha chiesto di trovare" in F.speciale(D1) and F.speciale("scrivi un messaggio per prenotare un tavolo") == "", "e l'AI sa che cosa scrivere per primo")
CON_CASELLA = "```testo\nBuongiorno,\nvorrei prenotare un tavolo per 4 persone per sabato sera alle 21:00.\n\nIl mio nome è [Nome].\n\nGrazie e cordiali saluti\n[Nome]\n```"
ver("Mario Rossi" not in K.scegli(D1, CON_CASELLA, "Buongiorno,\nvorrei prenotare un tavolo per 4 persone per sabato sera alle 21:00.\n\nIl mio nome è Mario Rossi.\n\nGrazie e cordiali saluti\nMario Rossi"), "nessuno firma al posto suo con un nome inventato")
ver("Fulvio Verdolini" in K.scegli(D1 + ", sono Fulvio Verdolini", CON_CASELLA, "Buongiorno,\nvorrei prenotare un tavolo per 4 persone per sabato sera alle 21:00.\n\nIl mio nome è Fulvio Verdolini.\n\nGrazie e cordiali saluti\nFulvio Verdolini"), "il suo sì")

print("== detto bene")
for prima, dopo in (("Vuoi che apro il sito?", "Vuoi che apra il sito?"), ("Gentile Professor [Cognome],\nle scrivo per la visita.", "Gentile Professore,\nle scrivo per la visita."),
                    ("```testo\nCiao\n```\n\nDopo il blocco: se mi scrivi il tuo nome lo inserisco.", "```testo\nCiao\n```\n\nSe mi scrivi il tuo nome lo inserisco."),
                    ("Ecco.\n\n```suggerimenti\n- Chiama il ristorante Verdolini\n- Altri ristoranti a Lecce\n```", "Ecco.\n\n```suggerimenti\n- Altri ristoranti a Lecce\n```")):
    ver(K.riempi("scrivi una mail", prima) == dopo, f"«{prima[:50]}»", K.riempi("scrivi una mail", prima))
nota = "Attenzione: questi recapiti non li ho letti in nessuna pagina: «0832 555 0100». Controllali prima di usarli."
sopra = L.sopra_la_domanda("Ecco due nomi.\n\n## Prossimo passo\nVuoi che cerchi gli orari?", nota)
ver(sopra.index("Attenzione") < sopra.index("## Prossimo passo") or sopra.index("Attenzione") > sopra.index("Vuoi che"), "la nota non resta sotto un titolo che parla d'altro", sopra)

print("== numeri letti e numeri inventati")
BENZINA = ("- Il prezzo medio della benzina è 1,864, sulle autostrade 1,911. (https://benzina.test/)", "33.6 * 1.911 = 64.2096")
for risposta, torna in (("Prezzo in autostrada oggi: 1,911 €/l", False), ("Costo: 33,6 l × 1,911 €/l = 64,21 €\n\n**Risultato:** 64,21 €", False), ("La benzina costa 1,92 € al litro", True)):
    v = PL.inventati(stato("quanto spendo di benzina da Bari a Roma con una macchina che fa 15 km al litro", *BENZINA), risposta)
    ver(bool(v) == torna, f"«{risposta[:50]}»", v)
v = PL.inventati(stato("quanto vale un telefono usato", "Annunci tra privati: 553 € e 693 €. Ricondizionato: 206 €"), "Tra privati ne chiedono 550 €+, ricondizionato 206 €.")
ver(not v, "«550 €+» è un limite, non un prezzo inventato", v)
ver("- Tel" not in (x := SP.pulita("**Casa della Chiave**\n- Via Porto 53, Lecce\n- Tel. 0832 555 0133 / 328 555 0144 (assistenza)\n- Orari: 9:00-14:00", "Casa della Chiave, Via Porto 53 Lecce, 9:00 14:00", "dove fanno le chiavi a Lecce?")) and "Via Porto 53" in x, "tolto un numero inventato, la riga «Tel.» non resta vuota", x)
TELEFONI = "| Modello | Prezzo | Link |\n|---|---|---|\n| Verdolini Galaxy A17 | 182 € | [Amazon](https://www.amazon.it/dp/B0ABCDEFGH) |"
x = I.senza_schede_inventate(TELEFONI, "Verdolini Galaxy A17 a 182 € (https://telefoni.test/)")
ver("B0ABCDEFGH" not in x and "amazon.it/s?k=" in x, "una scheda di negozio mai letta diventa la ricerca di quel prodotto", x)
ver(I.senza_schede_inventate(TELEFONI, "https://www.amazon.it/dp/B0ABCDEFGH") == TELEFONI, "una letta davvero resta")

print("== il giorno e l'anno che ha detto lui")
for chiesto, risposta, lette, dopo in (
        ("confrontami il treno e l'aereo da Bari a Milano il 10 gennaio", "Confronto per il 10 gennaio 2025", "", "Confronto per il 10 gennaio 2027"), ("che hotel ci sono a Rimini il 10 gennaio 2026?", "Per il 10 gennaio 2026: Verdolini", "", "Per il 10 gennaio 2026: Verdolini"),
        ("che hotel ci sono a Rimini il 10 gennaio?", "Offerta del 10 gennaio 2026", "Offerta del 10 gennaio 2026", "Offerta del 10 gennaio 2026"), ("ho preso il treno il 20 dicembre, posso avere il rimborso?", "Il 20 dicembre 2026 c'era sciopero", "", "Il 20 dicembre 2026 c'era sciopero"),
        ("chi è nato il 10 gennaio?", "Il 10 gennaio 1945 è nato", "", "Il 10 gennaio 1945 è nato"), ("due biglietti per il museo il 12 gennaio", "Il 12 gennaio 2026 è lunedì, e il lunedì è chiuso", "", "Il 12 gennaio 2026 è lunedì, e il lunedì è chiuso"), ("hotel per il 29 febbraio", "29 febbraio 2025", "", "29 febbraio 2025")):
    ver(T.anno_giusto(risposta, chiesto, ORA, lette) == dopo, f"«{chiesto[:60]}» → «{dopo[:50]}»", T.anno_giusto(risposta, chiesto, ORA, lette))

print("== si cerca con l'anno di adesso, e non con quello che ricorda l'AI")
for cerca, chiesto, dopo in (
        ("miglior tablet anziani videochiamate semplice 2024 2025 Italia", "che tablet compro per mia nonna", "miglior tablet anziani videochiamate semplice 2026 Italia"), ("prezzi skipass 2024-2025 Campo Felice", "dove posso sciare vicino a Roma e quanto costa lo skipass", "prezzi skipass 2026-2027 Campo Felice"),
        ("restaurantes tapas baratos Sevilla 2024", "busca un restaurante de tapas en Sevilla barato", "restaurantes tapas baratos Sevilla 2026"), ("TARI Lecce tariffe 2024", "quanto si paga di TARI a Lecce", "TARI Lecce tariffe 2026"), ('"lavastoviglie" "400 euro" prezzo 2025', "mi serve una lavastoviglie sotto i 400 euro", '"lavastoviglie" "400 euro" prezzo 2026'),
        ("pizzeria Bari recensioni 2025 2026", "una buona pizzeria a Bari", ""), ("vincitore Sanremo 2025", "chi ha vinto l'ultimo Sanremo", ""), ("legge di bilancio 2025 bonus mamme importo", "a quanto ammonta il bonus mamme", ""), ("prezzo Fiat Panda 2019 usata", "quanto vale la mia panda", ""), ("Fiat Panda 2019 prezzo", "quanto vale la mia panda del 2019", ""),
        ("costo 2025 euro", "quanto costa", ""), ("popolazione Lecce 2023", "quanti abitanti ha Lecce", ""), ("prezzo 2024 posti stadio", "quanto costa un posto allo stadio", ""), ("miglior ristorante Lecce 2024", "qual era il miglior ristorante di Lecce l'anno scorso", ""), ("treni Lecce Bari 31 dicembre 2026 prezzo", "treni per Bari domani", "")):
    ver(GG.anno_giusto(cerca, chiesto, ORA.date()) == (dopo or cerca), f"«{cerca}» → «{dopo or 'resta'}»", GG.anno_giusto(cerca, chiesto, ORA.date()))

print("== la data d'esempio è quella che viene")
AGOSTO = "una casa vacanze a Gallipoli per la prima settimana di agosto per 4 persone quanto viene"
ver(T.anno_giusto("Chiedi con date esatte (es. 3–10 agosto 2025).", AGOSTO, ORA) == "Chiedi con date esatte (es. 3–10 agosto 2027).", "«es. 3–10 agosto 2025» → 2027")
ver(T.anno_giusto("Prezzi aggiornati al 10 agosto 2025.", AGOSTO, ORA).endswith("2025.") and T.anno_giusto("Tariffe valide dal 1 agosto 2025.", AGOSTO, ORA).endswith("2025.") and T.anno_giusto("es. 3 agosto 2025", "quanto costava una casa vacanze ad agosto 2025", ORA) == "es. 3 agosto 2025", "la data di una pagina, e l'anno detto da lui, restano")

print("== nei testi da mandare niente che non ha detto lui")
CERCO, CALDAIA = "vi scrivo per candidarmi come cameriere. Ho esperienza in sala; sono disponibile la sera.", "la caldaia è rotta da tre giorni. Le ho inviato le foto del guasto e le chiedo di far intervenire un tecnico."
for domanda, testo, dopo in (("scrivimi due righe per candidarmi la sera", CERCO, "vi scrivo per candidarmi come cameriere. Sono disponibile la sera."), ("scrivimi due righe per candidarmi la sera, ho già esperienza", CERCO, CERCO),
                             ("scrivi una mail al padrone di casa: la caldaia è rotta da tre giorni", CALDAIA, "la caldaia è rotta da tre giorni. Le chiedo di far intervenire un tecnico."), ("scrivi al padrone di casa: la caldaia è rotta, le foto gliele ho mandate", CALDAIA, CALDAIA)):
    x = ND.senza_aggiunte(domanda, "```testo\nBuongiorno,\n\n" + testo + "\n\nGrazie\n```", "", "")
    ver(dopo in x, f"«{domanda}»: {dopo[-60:]}", x)

print("== «vuoi che apra questi link?»: li apre lui")
PIGRA = "Sì, ci sono diverse offerte per camerieri a Lecce anche in questo periodo. I principali portali mostrano decine di annunci aggiornati, con contratti full-time, part-time e stagionali.\n\nVuoi che ti apra qualcuno di questi link per vedere i dettagli (orari, requisiti, come candidarsi)?"
PIENA = "Ecco due annunci di oggi:\n- **Trattoria Verdolini**, centro storico: cameriere di sala, sera, 6 giorni su 7.\n- **Bar Fulvio**, viale Marche: part-time, mattina."
r, _ = in_chat([], "cercano camerieri a Lecce?", [("ricerca_web", {"query": "camerieri cercasi Lecce"})], PIGRA, PIENA, trovato="Offerte camerieri Lecce, 34 annunci\nhttps://lavoro.example/lecce")
ver("Trattoria Verdolini" in r["reply"] and "Vuoi che ti apra" not in r["reply"], "gli annunci li riporta lui, senza chiedere", r["reply"])
def si_offre(testo, **altro): return bool(A.aprile_tu({"nomi_attivi": {"ricerca_web", "leggi_pagina_web"}, "user_message": "cercano camerieri a Lecce?", "messages": [{"role": "user", "content": "cercano camerieri a Lecce?"}], **altro}, testo))
ver(si_offre(PIGRA) and si_offre("Alcuni aderiscono e altri no. Se vuoi, controllo i siti ufficiali dei singoli per dirti quali aderiscono."), "chi si offre di aprire e non dice niente torna indietro")
ver(not si_offre(PIENA + "\n\nVuoi che ti apra uno di questi annunci?") and not si_offre(PIGRA, sul_pc=True) and not si_offre(PIGRA, vocale=True) and not si_offre("Per l'inglese puoi dire quale Wikipedia vuoi aprire, la pagina principale o un'altra?"), "chi ha già dato qualcosa resta com'è")

print("== corsi, case, servizi: si cercano, senza chiedere altro")
for f in ("un corso di cucina a Bari a gennaio", "corsi di inglese a Lecce", "una casa vacanze a Gallipoli per la prima settimana di agosto per 4 persone quanto viene", "cercano camerieri a Lecce?", "offerte di lavoro a Lecce come commesso", "dove posso giocare a padel a Lecce stasera", "una baby sitter a Lecce", "un fioraio aperto a Lecce",
          "una pasticceria a Lecce che fa le torte di compleanno su ordinazione", "una sala per feste a Lecce per 30 persone"):
    ver(DC.cosa_cercare(f, (), ORA), f"«{f}» si cerca")
for f in ("lavoro a Bari come magazziniere", "ho un corso di cucina a Bari domani", "il corso di mio figlio a Bari", "la casa di mia nonna a Gallipoli", "badante a Lecce per mia madre con l'Alzheimer", "un corso di cucina a Bari per mio marito che è depresso", "corso per smettere di bere a Lecce", "cercano mio fratello a Lecce", "ho visto un appartamento a Lecce", "quando è il compleanno di Fulvio"):
    ver(not DC.cosa_cercare(f, (), ORA), f"«{f}» resta qui", DC.cosa_cercare(f, (), ORA))
for f, dentro in (("a Bari sabato cosa c'è di bello?", "sabato 2 gennaio 2027"), ("concerti a Bari venerdì", "venerdì 1 gennaio 2027"), ("mercatini a Lecce la domenica", "la domenica"), ("eventi a Lecce sabato prossimo", "sabato prossimo"), ("eventi a Lecce sabato 9 gennaio", "sabato 9 gennaio")):
    ver((x := DC.cosa_cercare(f, (), ORA)) and dentro in x.testo and x.testo.count("gennaio") <= 1, f"«{f}» → «{dentro}»", x and x.testo)
ver(not RC._VIA.search("**Lecce Padel Club** – Via S. Pietro in Lama, 4 campi indoor.") and RC._VIA.search("Via Roma 4, campi da tennis"), "«Via S. Pietro in Lama, 4 campi»: il 4 non è il civico")

print("== quello che vuole sapere, e non solo le categorie")
CATEGORIE = "Per Capodanno ci sono diverse proposte:\n- **Trattorie e pizzerie**: da 50 a 70 €\n- **Ristoranti classici con musica**: da 80 a 120 €\n- **Ristoranti stellati**: da 150 a 300 €"
ver(A.solo_categorie("ristoranti aperti a capodanno a lecce e quanto costa il cenone", CATEGORIE), "«trattorie», «ristoranti classici»: quali, non lo dice")
ver(not A.solo_categorie("ristoranti aperti a capodanno a lecce", "- **Trattoria Verdolini**: 60 €\n- **Osteria del Faro**: 70 €\n- **Pizzeria Ines**: 45 €"), "coi nomi va bene")
ver(not A.solo_categorie("che differenza c'è tra osterie e ristoranti a Lecce", CATEGORIE), "se chiede la differenza, le categorie sono la risposta")
m = A.che_cosa(stato("mi serve un idraulico a Lecce", "Verdolini impianti, via Porto 12 Lecce"), "Ti consiglio **Verdolini impianti**, in via Porto 12: per il telefono guarda sul suo sito.")
ver(m and "telefono" in m.perche, "un idraulico senza il telefono non serve", m)
ver(not A._inventati(stato("mi sento solo, con chi posso parlare?"), "Chiama il Telefono Amico, 02 2327 2327."), "il Telefono Amico non è un numero inventato")

print("== le parole per il negozio e per l'AI")
for frase, cosa in (("mi consigli un telefono sotto i 200 euro con una buona batteria", "telefono"), ("lavastoviglie da incasso con una buona classe energetica sotto i 500 euro", "lavastoviglie da incasso"), ("zaino con tante tasche", "zaino con tante tasche")):
    ver(C.capisci(frase).cosa == cosa, f"«{frase}» → «{cosa}»", C.capisci(frase).cosa)
for frase, si in (("friggitrice ad aria per 4 persone quale prendo sotto i 100 euro", False), ("mi conviene 1.450 euro a 5 minuti o 1.600 a 50 minuti?", True), ("meglio un affitto da 600 euro o da 700 euro al mese?", True)):
    ver(F.coi_numeri(frase) is si, f"{'due cose da mettere a confronto' if si else 'niente conti'}: «{frase}»")
for frase, dopo in (("ho finito di leggere il libro Fabbricante di lacrime, trovamene uno simile", "trovami libro simile a Fabbricante di lacrime"), ("ho visto il film Interstellar, trovamene uno simile", "trovami film simile a Interstellar"), ("ho finito il libro di Harry Potter, trovamene uno simile", "trovami libro simile a Harry Potter"),
                    ("ho letto il tuo messaggio, trovamene un altro", "ho letto il tuo messaggio, trovamene un altro")):
    ver(S.col_suo_nome(frase) == dopo, f"«{frase[:60]}»", S.col_suo_nome(frase))
esci()
